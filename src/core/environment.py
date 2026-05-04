"""
MDP Environment — State Machine for Selfish Mining
====================================================

Implements the Bitcoin mining environment as an MDP following
Sapirshtein et al. (2016). The environment:

1. Generates block discovery events via Poisson process
2. Applies strategy decisions to transition between states
3. Tracks block rewards (attacker vs honest revenue)

Block Discovery Model:
    Block inter-arrival times follow Exp(λ) where λ is the total
    network hash rate. The discoverer (attacker vs honest) is determined
    by a Bernoulli trial with probability α for the attacker.

    Using numpy.random.exponential(scale=1/λ) as specified in PROJECT.md.

State Transition Rules (Table 1 from paper):
    See State.available_actions() for preconditions and
    Environment._apply_action() for transition effects.
"""

from __future__ import annotations
import numpy as np
from dataclasses import dataclass, field
from typing import Optional

from src.core.state import State, Action, ForkState, INITIAL_STATE
from src.core.strategies import Strategy


@dataclass
class BlockEvent:
    """Record of a single block discovery event.

    Attributes:
        timestamp: Simulation time of block discovery (seconds).
        miner: 'attacker' or 'honest'.
        action_taken: The action the attacker chose after this event.
        state_before: MDP state before the event.
        state_after: MDP state after transition.
        blocks_published: Number of blocks published by attacker in this step.
        was_orphaned: Whether honest blocks were orphaned.
    """
    timestamp: float
    miner: str
    action_taken: Action
    state_before: State
    state_after: State
    blocks_published: int = 0
    honest_blocks_orphaned: int = 0
    attacker_blocks_orphaned: int = 0


@dataclass
class SimulationMetrics:
    """Running metrics for a single simulation episode.

    Revenue is computed as relative revenue:
        REV = attacker_blocks / total_blocks

    This matches the paper's objective function.
    """
    total_blocks: int = 0
    attacker_blocks: int = 0
    honest_blocks: int = 0
    orphaned_honest: int = 0
    orphaned_attacker: int = 0
    total_forks: int = 0
    match_actions: int = 0
    override_actions: int = 0
    adopt_actions: int = 0
    max_private_chain: int = 0

    @property
    def attacker_revenue(self) -> float:
        """Relative revenue: fraction of main-chain blocks from attacker."""
        if self.total_blocks == 0:
            return 0.0
        return self.attacker_blocks / self.total_blocks

    @property
    def orphan_rate(self) -> float:
        """Fraction of all discovered blocks that were orphaned."""
        total_discovered = (
            self.total_blocks + self.orphaned_honest + self.orphaned_attacker
        )
        if total_discovered == 0:
            return 0.0
        return (self.orphaned_honest + self.orphaned_attacker) / total_discovered


class Environment:
    """MDP Environment for Bitcoin selfish mining simulation.

    Models the interaction between an attacker (with hashrate fraction α)
    and the honest network (with hashrate fraction 1-α).

    The environment uses a Poisson process for block arrivals and maintains
    the MDP state (la, lh, fork) with transitions per Table 1.

    Args:
        alpha: Attacker's fraction of total hashrate. Must be in (0, 0.5).
        gamma: Fraction of honest miners who mine on attacker's block during
               a fork. Models connectivity advantage. Must be in [0, 1].
        seed: Random seed for reproducibility. If None, non-deterministic.
        lambda_rate: Total network block discovery rate (blocks/second).
                     Default: 1/600 (one block per 10 minutes, Bitcoin average).

    Example:
        >>> env = Environment(alpha=0.3, gamma=0.0, seed=42)
        >>> from src.core.strategies import SM1Strategy
        >>> result = env.run_episode(SM1Strategy(), num_blocks=10000)
        >>> print(f"REV = {result.attacker_revenue:.4f}")
    """

    def __init__(
        self,
        alpha: float,
        gamma: float = 0.0,
        seed: Optional[int] = None,
        lambda_rate: float = 1 / 600,
    ):
        if not 0.0 < alpha < 0.5:
            raise ValueError(f"alpha must be in (0, 0.5), got {alpha}")
        if not 0.0 <= gamma <= 1.0:
            raise ValueError(f"gamma must be in [0, 1], got {gamma}")

        self.alpha = alpha
        self.gamma = gamma
        self.lambda_rate = lambda_rate
        self._rng = np.random.default_rng(seed)
        self._state: State = INITIAL_STATE
        self._time: float = 0.0
        self._metrics = SimulationMetrics()
        self._block_log: list[BlockEvent] = []

    @property
    def state(self) -> State:
        return self._state

    @property
    def metrics(self) -> SimulationMetrics:
        return self._metrics

    @property
    def block_log(self) -> list[BlockEvent]:
        return self._block_log

    def reset(self, seed: Optional[int] = None) -> None:
        """Reset environment to initial state."""
        if seed is not None:
            self._rng = np.random.default_rng(seed)
        self._state = INITIAL_STATE
        self._time = 0.0
        self._metrics = SimulationMetrics()
        self._block_log = []

    def _discover_block(self) -> str:
        """Determine who discovers the next block.

        Uses Bernoulli trial: attacker discovers with probability α,
        honest discovers with probability (1 - α).

        Returns:
            'attacker' or 'honest'
        """
        return 'attacker' if self._rng.random() < self.alpha else 'honest'

    def _advance_time(self) -> float:
        """Advance simulation clock by Poisson inter-arrival time.

        Block inter-arrival times are exponentially distributed:
            Δt ~ Exp(λ) where λ is total network hash rate.

        Returns:
            The new simulation timestamp.
        """
        dt = self._rng.exponential(scale=1.0 / self.lambda_rate)
        self._time += dt
        return self._time

    def _apply_natural_transition(self, discoverer: str) -> State:
        """Apply the natural state change from a block discovery.

        Before the attacker makes a decision, the state updates based
        on who found the block:
            - Attacker finds block: la += 1
            - Honest finds block: lh += 1

        Fork state transitions:
            - If fork was IRRELEVANT and honest finds while la > 0: stays IRRELEVANT
            - If fork was ACTIVE: stays ACTIVE until resolved
            - If fork was RELEVANT: stays RELEVANT until resolved
        """
        la, lh, fork = self._state.la, self._state.lh, self._state.fork

        if discoverer == 'attacker':
            la += 1
        else:
            lh += 1

        return State(la=la, lh=lh, fork=fork)

    def _apply_action(
        self, state: State, action: Action, discoverer: str
    ) -> tuple[State, int, int, int]:
        """Apply attacker's action to transition to next state.

        Returns:
            (new_state, attacker_reward, honest_reward, orphaned_honest)

        State transitions follow Sapirshtein et al. Table 1:

        ADOPT:
            - Attacker abandons private chain
            - All attacker blocks orphaned
            - Honest blocks become canonical
            - Reset to (0, 0, irrelevant) after crediting honest

        OVERRIDE:
            - Attacker publishes lh + 1 blocks
            - All honest blocks in the fork are orphaned
            - Remaining private blocks carried forward
            - New state: (la - lh - 1, 0, irrelevant)

        MATCH:
            - Attacker publishes la blocks to match honest chain
            - Fork becomes ACTIVE: γ fraction of honest mine on attacker's
            - If match succeeds: attacker gets those blocks
            - State: (la, lh, active)

        WAIT:
            - No publication; state unchanged from natural transition
        """
        la, lh, fork = state.la, state.lh, state.fork
        attacker_reward = 0
        honest_reward = 0
        orphaned_honest = 0
        orphaned_attacker = 0

        if action == Action.ADOPT:
            # Attacker gives up. Honest blocks become canonical.
            honest_reward = lh
            orphaned_attacker = la
            new_state = INITIAL_STATE
            self._metrics.adopt_actions += 1

        elif action == Action.OVERRIDE:
            # Attacker publishes lh+1 blocks, orphaning all honest blocks
            if la <= lh:
                raise ValueError(
                    f"Cannot OVERRIDE: la={la} must be > lh={lh}"
                )
            attacker_reward = lh + 1  # Attacker's blocks accepted
            orphaned_honest = lh       # Honest blocks orphaned
            remaining = la - lh - 1    # Remaining private blocks
            new_state = State(
                la=remaining, lh=0,
                fork=ForkState.IRRELEVANT if remaining == 0 else ForkState.RELEVANT
            )
            self._metrics.override_actions += 1

        elif action == Action.MATCH:
            # Attacker publishes to match honest chain — starts a race
            if la < lh or la == 0:
                raise ValueError(
                    f"Cannot MATCH: la={la} must be >= lh={lh} and > 0"
                )
            new_state = State(la=la, lh=lh, fork=ForkState.ACTIVE)
            self._metrics.match_actions += 1
            self._metrics.total_forks += 1

        elif action == Action.WAIT:
            new_state = self._state

        else:
            raise ValueError(f"Unknown action: {action}")

        return new_state, attacker_reward, honest_reward, orphaned_honest, orphaned_attacker

    def step(self, strategy: Strategy) -> BlockEvent:
        """Advance the environment by one event.
        
        Args:
            strategy: The mining strategy dictating the attacker's action.
            
        Returns:
            A BlockEvent recording the state transition and rewards.
        """
        state_before = self._state
        timestamp = self._advance_time()
        discoverer = self._discover_block()

        # Handle active fork resolution natively before the strategy decides
        if self._state.fork == ForkState.ACTIVE and discoverer == 'honest':
            la = self._state.la
            lh = self._state.lh
            
            if self._rng.random() < self.gamma:
                atk_reward = la
                hon_reward = 1
                orphaned = lh
                
                self._metrics.attacker_blocks += atk_reward
                self._metrics.honest_blocks += hon_reward
                self._metrics.total_blocks += atk_reward + hon_reward
                self._metrics.orphaned_honest += orphaned
                
                self._state = INITIAL_STATE
                
                event = BlockEvent(
                    timestamp=timestamp,
                    miner=discoverer,
                    action_taken=Action.WAIT,
                    state_before=state_before,
                    state_after=self._state,
                    blocks_published=atk_reward,
                    honest_blocks_orphaned=orphaned,
                )
                self._block_log.append(event)
                return event
            else:
                atk_reward = 0
                hon_reward = lh + 1
                orphaned_attacker = la
                
                self._metrics.attacker_blocks += atk_reward
                self._metrics.honest_blocks += hon_reward
                self._metrics.total_blocks += atk_reward + hon_reward
                self._metrics.orphaned_attacker += orphaned_attacker
                
                self._state = INITIAL_STATE
                
                event = BlockEvent(
                    timestamp=timestamp,
                    miner=discoverer,
                    action_taken=Action.WAIT,
                    state_before=state_before,
                    state_after=self._state,
                    blocks_published=atk_reward,
                    honest_blocks_orphaned=0,
                )
                self._block_log.append(event)
                return event

        intermediate_state = self._apply_natural_transition(discoverer)
        self._state = intermediate_state
        
        action = strategy.decide(self._state)
        available = self._state.available_actions()
        if action not in available:
            action = Action.WAIT

        new_state, atk_reward, hon_reward, orphaned_honest, orphaned_attacker = self._apply_action(
            self._state, action, discoverer
        )
        self._state = new_state

        # 6. Update metrics
        self._metrics.attacker_blocks += atk_reward
        self._metrics.honest_blocks += hon_reward
        self._metrics.total_blocks += atk_reward + hon_reward
        self._metrics.orphaned_honest += orphaned_honest
        self._metrics.orphaned_attacker += orphaned_attacker
        self._metrics.max_private_chain = max(
            self._metrics.max_private_chain, self._state.la
        )

        # 7. Record event
        event = BlockEvent(
            timestamp=timestamp,
            miner=discoverer,
            action_taken=action,
            state_before=state_before,
            state_after=self._state,
            blocks_published=atk_reward,
            honest_blocks_orphaned=orphaned_honest,
        )
        self._block_log.append(event)

        return event

    def run_episode(
        self,
        strategy: Strategy,
        num_blocks: int = 100_000,
        record_log: bool = False,
    ) -> SimulationMetrics:
        """Run a complete simulation episode.

        Simulates `num_blocks` total block discoveries and returns metrics.

        Args:
            strategy: Mining strategy for the attacker.
            num_blocks: Total number of block discoveries to simulate.
            record_log: If True, keep full block event log (memory intensive).

        Returns:
            SimulationMetrics with final revenue and statistics.
        """
        self.reset()

        if not record_log:
            self._block_log = []  # Don't accumulate events

        for _ in range(num_blocks):
            event = self.step(strategy)
            if not record_log:
                self._block_log = []  # Clear after each step

        return self._metrics
