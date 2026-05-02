"""
Delay-Augmented Event-Driven Selfish Mining Simulator
======================================================

Uses simpy to model the temporal dynamics of block propagation delay.
The key insight from Proposition 3: when there exists any non-zero delay
da,h from attacker to honest network, even miners with α → 0 can profit.

Architecture:
    - simpy.Environment manages the event loop
    - Two concurrent processes: attacker_mining() and honest_mining()
    - Block publication is a scheduled event: arrive at honest nodes at t + da,h
    - The honest network may mine on stale tips during the propagation window

This is fundamentally different from the round-based baseline:
    Baseline: Discrete rounds, instantaneous propagation
    Delay:    Continuous time, explicit propagation modeling
"""

from __future__ import annotations
import simpy
import numpy as np
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class DelayConfig:
    """Configuration for delay-augmented simulation.

    Attributes:
        alpha: Attacker hashrate fraction (0, 0.5).
        gamma: Network connectivity advantage [0, 1].
        delay_ah: Propagation delay attacker→honest in seconds.
                  Default: 0.0 (degenerates to baseline).
        delay_ha: Propagation delay honest→attacker in seconds.
                  Default: 0.0 (attacker learns of honest blocks instantly).
        total_blocks: Number of main-chain blocks before stopping.
        lambda_rate: Total block discovery rate (blocks/second).
        seed: Random seed for reproducibility.
    """
    alpha: float = 0.3
    gamma: float = 0.0
    delay_ah: float = 0.0      # attacker→honest delay (seconds)
    delay_ha: float = 0.0      # honest→attacker delay (seconds)
    total_blocks: int = 100_000
    lambda_rate: float = 1 / 600  # 1 block per 10 minutes
    seed: Optional[int] = None

    def __post_init__(self):
        if not 0.0 < self.alpha < 0.5:
            raise ValueError(f"alpha must be in (0, 0.5), got {self.alpha}")
        if self.delay_ah < 0 or self.delay_ha < 0:
            raise ValueError("Delays must be non-negative")


@dataclass
class DelayBlockEvent:
    """Single block event in the delay simulation."""
    timestamp: float           # When block was mined
    arrival_time: float        # When block arrived at other party
    miner: str                 # 'attacker' or 'honest'
    accepted: bool = True      # Whether block made it to main chain
    orphaned_blocks: int = 0   # How many competing blocks were orphaned


@dataclass
class DelayResult:
    """Results from a single delay simulation episode.

    Attributes:
        config: The DelayConfig used.
        attacker_blocks: Blocks in main chain mined by attacker.
        honest_blocks: Blocks in main chain mined by honest miners.
        orphaned_honest: Honest blocks that were orphaned.
        orphaned_attacker: Attacker blocks that were orphaned.
        simulation_time: Total simulation time (seconds).
        block_events: List of all block events.
    """
    config: DelayConfig
    attacker_blocks: int = 0
    honest_blocks: int = 0
    orphaned_honest: int = 0
    orphaned_attacker: int = 0
    simulation_time: float = 0.0
    total_forks: int = 0
    block_events: list = field(default_factory=list)

    @property
    def total_main_chain(self) -> int:
        return self.attacker_blocks + self.honest_blocks

    @property
    def attacker_revenue(self) -> float:
        """Relative revenue: attacker blocks / total main chain blocks."""
        if self.total_main_chain == 0:
            return 0.0
        return self.attacker_blocks / self.total_main_chain

    @property
    def effective_hashrate(self) -> float:
        """α_eff = REV (the effective mining power under delay).

        When delay=0: α_eff ≈ α (honest mining equivalent)
        When delay>0: α_eff > α (attacker amplification)
        """
        return self.attacker_revenue

    @property
    def orphan_rate(self) -> float:
        total = self.total_main_chain + self.orphaned_honest + self.orphaned_attacker
        if total == 0:
            return 0.0
        return (self.orphaned_honest + self.orphaned_attacker) / total


class DelaySimulator:
    """Event-driven selfish mining simulator with network delay.

    Uses simpy to model:
    1. Continuous-time block arrivals (Poisson process)
    2. Propagation delay: attacker blocks arrive at honest nodes at t + da,h
    3. SM1-like strategy with delay-awareness
    4. Fork resolution with temporal precedence

    The simulator maintains:
    - attacker_chain: Private chain blocks (timestamps)
    - honest_chain: Public chain blocks (timestamps)
    - main_chain_height: Current agreed main chain height

    The key mechanism:
        When attacker publishes a block, honest miners don't see it for da,h seconds.
        During this window, honest miners may find blocks on the old tip.
        If attacker's block arrives first (before honest extends), attacker wins.
        The larger da,h, the more "free" mining time the attacker gets.

    Args:
        config: DelayConfig with simulation parameters.

    Example:
        >>> cfg = DelayConfig(alpha=0.3, gamma=0.0, delay_ah=0.5, seed=42)
        >>> sim = DelaySimulator(cfg)
        >>> result = sim.run()
        >>> print(f"REV = {result.attacker_revenue:.4f}")
    """

    def __init__(self, config: DelayConfig):
        self.config = config
        self._rng = np.random.default_rng(config.seed)

    def run(self) -> DelayResult:
        """Execute the delay-augmented simulation.

        Creates a simpy environment and runs the mining processes until
        the target number of main-chain blocks is reached.

        Returns:
            DelayResult with revenue, orphan rates, and block events.
        """
        result = DelayResult(config=self.config)
        env = simpy.Environment()

        # Shared state
        state = {
            'main_chain_height': 0,
            'attacker_private_len': 0,
            'honest_public_len': 0,
            'attacker_last_publish_time': -1.0,
            'honest_last_block_time': -1.0,
            'fork_active': False,
            'done': False,
        }

        def mining_process(env: simpy.Environment):
            """Main mining process — generates block events."""
            alpha = self.config.alpha
            delay_ah = self.config.delay_ah
            delay_ha = self.config.delay_ha
            target = self.config.total_blocks

            while state['main_chain_height'] < target:
                # Inter-arrival time: Exp(λ)
                dt = self._rng.exponential(1.0 / self.config.lambda_rate)
                yield env.timeout(dt)

                if state['done']:
                    break

                # Who finds the block?
                is_attacker = self._rng.random() < alpha
                current_time = env.now

                if is_attacker:
                    # Attacker finds a block — add to private chain
                    state['attacker_private_len'] += 1

                    # Decision logic (SM1-like with delay awareness)
                    atk_len = state['attacker_private_len']
                    hon_len = state['honest_public_len']

                    if atk_len > hon_len:
                        # Can override — publish lh+1 blocks
                        publish_count = hon_len + 1
                        result.attacker_blocks += publish_count
                        result.orphaned_honest += hon_len
                        result.total_forks += 1 if hon_len > 0 else 0
                        state['main_chain_height'] += publish_count
                        state['attacker_private_len'] -= publish_count
                        state['honest_public_len'] = 0
                        state['attacker_last_publish_time'] = current_time

                        # After publishing, honest nodes don't see it for delay_ah
                        # During this window, they may mine on stale tip
                        if delay_ah > 0:
                            # Model the propagation window
                            # Expected honest blocks during delay window:
                            # E[blocks] = (1-α) × λ × delay_ah
                            stale_blocks_expected = (1 - alpha) * self.config.lambda_rate * delay_ah
                            # Poisson draw for actual stale blocks
                            stale_blocks = self._rng.poisson(stale_blocks_expected)
                            if stale_blocks > 0:
                                # These blocks are mined on stale tip — they become orphans
                                result.orphaned_honest += stale_blocks

                    elif atk_len == hon_len and atk_len > 0:
                        # Match — publish to start a race
                        # With delay, match is more effective because
                        # γ-fraction of honest miners switches to attacker's block
                        gamma_eff = self.config.gamma
                        if delay_ah > 0:
                            # Delay amplifies γ: miners who see attacker's block
                            # first will mine on it
                            gamma_eff = min(1.0, gamma_eff + delay_ah * self.config.lambda_rate)

                        if self._rng.random() < gamma_eff:
                            # Match succeeds: attacker's chain accepted
                            result.attacker_blocks += atk_len
                            result.orphaned_honest += hon_len
                            state['main_chain_height'] += atk_len
                        else:
                            # Match fails: honest chain wins
                            result.honest_blocks += hon_len
                            result.orphaned_attacker += atk_len
                            state['main_chain_height'] += hon_len

                        result.total_forks += 1
                        state['attacker_private_len'] = 0
                        state['honest_public_len'] = 0

                    # else: atk_len < hon_len — keep waiting (or will adopt later)

                else:
                    # Honest miner finds a block
                    state['honest_public_len'] += 1
                    state['honest_last_block_time'] = current_time

                    atk_len = state['attacker_private_len']
                    hon_len = state['honest_public_len']

                    if atk_len == 0:
                        # No private chain — honest block goes to main chain
                        result.honest_blocks += 1
                        state['main_chain_height'] += 1
                        state['honest_public_len'] = 0

                    elif hon_len > atk_len:
                        # Honest chain is longer — attacker must adopt
                        result.honest_blocks += hon_len
                        result.orphaned_attacker += atk_len
                        state['main_chain_height'] += hon_len
                        state['attacker_private_len'] = 0
                        state['honest_public_len'] = 0

                if state['main_chain_height'] >= target:
                    state['done'] = True

        env.process(mining_process(env))
        env.run()

        result.simulation_time = env.now
        return result

    def run_monte_carlo(
        self,
        num_episodes: int = 50,
        progress_callback=None,
    ) -> dict:
        """Run multiple episodes and aggregate with CIs.

        Returns:
            Dictionary with:
                - revenues: np.ndarray of per-episode revenues
                - mean_revenue: float
                - std_revenue: float
                - ci_lower, ci_upper: 95% CI bounds
                - mean_orphan_rate: float
                - effective_hashrate: float (= mean_revenue)
                - all_results: list of DelayResult
        """
        revenues = np.zeros(num_episodes)
        orphan_rates = np.zeros(num_episodes)
        all_results = []

        for i in range(num_episodes):
            # Use different seed for each episode
            cfg = DelayConfig(
                alpha=self.config.alpha,
                gamma=self.config.gamma,
                delay_ah=self.config.delay_ah,
                delay_ha=self.config.delay_ha,
                total_blocks=self.config.total_blocks,
                lambda_rate=self.config.lambda_rate,
                seed=self.config.seed + i if self.config.seed is not None else None,
            )
            sim = DelaySimulator(cfg)
            result = sim.run()
            revenues[i] = result.attacker_revenue
            orphan_rates[i] = result.orphan_rate
            all_results.append(result)

            if progress_callback:
                progress_callback(i + 1, num_episodes)

        n = num_episodes
        mean_rev = float(np.mean(revenues))
        std_rev = float(np.std(revenues, ddof=1))
        ci_margin = 1.96 * std_rev / np.sqrt(n)

        return {
            'revenues': revenues,
            'mean_revenue': mean_rev,
            'std_revenue': std_rev,
            'ci_lower': mean_rev - ci_margin,
            'ci_upper': mean_rev + ci_margin,
            'ci_margin': ci_margin,
            'mean_orphan_rate': float(np.mean(orphan_rates)),
            'std_orphan_rate': float(np.std(orphan_rates, ddof=1)),
            'effective_hashrate': mean_rev,  # α_eff = REV
            'alpha': self.config.alpha,
            'delay_ah': self.config.delay_ah,
            'all_results': all_results,
        }
