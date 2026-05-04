"""
Difficulty Adjustment Exploitation Simulator
=============================================

Models the second-order revenue advantage of selfish mining caused by
Bitcoin's difficulty retargeting mechanism (every 2016 blocks).

Key insight (Attack D from critical review):
    During block withholding, the apparent block rate drops because
    fewer blocks reach the public chain. Bitcoin's protocol responds
    by lowering difficulty. When the attacker releases their private
    chain, subsequent mining happens at reduced difficulty — a hidden
    economic amplifier not captured by the stationary MDP model.

Defense 4 (Penalty-Enhanced Difficulty):
    D_new = D_old * (target_time / actual_time) * (1 + beta * orphan_rate)
    If orphan rates spike (indicating withholding), difficulty doesn't
    decrease as aggressively, neutralizing the exploit.
"""

from __future__ import annotations
import numpy as np
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class DifficultyConfig:
    """Configuration for difficulty-adjustment simulation.

    Attributes:
        alpha: Attacker hashrate fraction.
        gamma: Network connectivity advantage.
        retarget_interval: Blocks between difficulty adjustments (Bitcoin = 2016).
        target_block_time: Expected seconds per block (Bitcoin = 600).
        num_epochs: Number of difficulty epochs to simulate.
        seed: Random seed.
    """
    alpha: float = 0.30
    gamma: float = 0.0
    retarget_interval: int = 2016
    target_block_time: float = 600.0
    num_epochs: int = 5
    seed: Optional[int] = None

    def __post_init__(self):
        if not 0.0 < self.alpha < 0.5:
            raise ValueError(f"alpha must be in (0, 0.5), got {self.alpha}")


@dataclass
class EpochResult:
    """Results for a single difficulty epoch."""
    epoch_number: int
    difficulty: float
    actual_block_time: float
    attacker_blocks: int
    honest_blocks: int
    orphaned_blocks: int
    epoch_revenue: float
    difficulty_change: float  # percentage change


@dataclass
class DifficultyResult:
    """Aggregate results across all epochs."""
    config: DifficultyConfig
    epochs: list = field(default_factory=list)
    total_attacker_revenue: float = 0.0
    baseline_revenue: float = 0.0  # what SM1 gets without exploit
    difficulty_exploit_bonus: float = 0.0
    final_difficulty: float = 1.0
    initial_difficulty: float = 1.0


class DifficultyExploitSimulator:
    """Simulates selfish mining with dynamic difficulty adjustments.

    Each epoch runs an SM1-style simulation for `retarget_interval` blocks.
    After each epoch, difficulty is adjusted based on the observed block rate.
    Because selfish mining withholds blocks, the apparent rate is slower,
    causing difficulty to drop — benefiting the attacker in subsequent epochs.

    Args:
        config: DifficultyConfig with simulation parameters.
    """

    def __init__(self, config: DifficultyConfig):
        self.config = config
        self._rng = np.random.default_rng(config.seed)

    def _run_epoch(self, difficulty: float, epoch_num: int) -> EpochResult:
        """Run a single difficulty epoch with SM1 strategy."""
        alpha = self.config.alpha
        gamma = self.config.gamma
        target = self.config.retarget_interval

        # Effective block time scales inversely with difficulty
        effective_block_time = self.config.target_block_time * difficulty
        total_time = 0.0

        la = 0
        lh = 0
        attacker_blocks = 0
        honest_blocks = 0
        orphaned = 0
        main_height = 0

        while main_height < target:
            # Poisson inter-arrival scaled by difficulty
            dt = self._rng.exponential(effective_block_time)
            total_time += dt

            is_attacker = self._rng.random() < alpha

            if is_attacker:
                la += 1
                if la > lh:
                    publish = lh + 1
                    attacker_blocks += publish
                    orphaned += lh
                    main_height += publish
                    la -= publish
                    lh = 0
                elif la == lh and la > 0:
                    if self._rng.random() < gamma:
                        attacker_blocks += la
                        main_height += la
                    else:
                        honest_blocks += lh
                        main_height += lh
                    orphaned += min(la, lh)
                    la = 0
                    lh = 0
            else:
                lh += 1
                if la == 0:
                    honest_blocks += 1
                    main_height += 1
                    lh = 0
                elif lh > la:
                    honest_blocks += lh
                    orphaned += la
                    main_height += lh
                    la = 0
                    lh = 0

        actual_block_time = total_time / main_height if main_height > 0 else effective_block_time
        total = attacker_blocks + honest_blocks
        epoch_rev = attacker_blocks / total if total > 0 else 0

        # Difficulty adjustment
        ratio = self.config.target_block_time / actual_block_time
        # Bitcoin clamps adjustment to [0.25, 4.0]
        ratio = max(0.25, min(4.0, ratio))
        new_difficulty = difficulty * ratio
        diff_change = (new_difficulty - difficulty) / difficulty * 100

        return EpochResult(
            epoch_number=epoch_num,
            difficulty=new_difficulty,
            actual_block_time=actual_block_time,
            attacker_blocks=attacker_blocks,
            honest_blocks=honest_blocks,
            orphaned_blocks=orphaned,
            epoch_revenue=epoch_rev,
            difficulty_change=diff_change,
        )

    def run(self) -> DifficultyResult:
        """Run the full difficulty-exploit simulation across all epochs."""
        result = DifficultyResult(config=self.config)
        difficulty = 1.0
        result.initial_difficulty = difficulty

        total_atk = 0
        total_hon = 0

        for epoch in range(self.config.num_epochs):
            epoch_res = self._run_epoch(difficulty, epoch)
            result.epochs.append(epoch_res)
            difficulty = epoch_res.difficulty
            total_atk += epoch_res.attacker_blocks
            total_hon += epoch_res.honest_blocks

        result.final_difficulty = difficulty
        total = total_atk + total_hon
        result.total_attacker_revenue = total_atk / total if total > 0 else 0

        # Baseline: what SM1 gets in a stationary model (no difficulty change)
        # Run one epoch at constant difficulty=1.0 to estimate
        baseline_epoch = self._run_epoch(1.0, -1)
        result.baseline_revenue = baseline_epoch.epoch_revenue

        result.difficulty_exploit_bonus = result.total_attacker_revenue - result.baseline_revenue

        return result


def penalty_difficulty_adjustment(
    old_difficulty: float,
    target_time: float,
    actual_time: float,
    orphan_rate: float,
    beta: float = 2.0,
) -> dict:
    """Compute the penalty-enhanced difficulty adjustment (Defense 4).

    Standard Bitcoin:
        D_new = D_old * (target / actual)

    Proposed:
        D_new = D_old * (target / actual) * (1 + beta * orphan_rate)

    Args:
        old_difficulty: Current difficulty.
        target_time: Expected time for the retarget interval.
        actual_time: Observed time for the retarget interval.
        orphan_rate: Observed orphan/stale block rate.
        beta: Penalty coefficient.

    Returns:
        Dict comparing standard vs penalty-enhanced adjustment.
    """
    ratio = target_time / actual_time
    ratio = max(0.25, min(4.0, ratio))

    standard_new = old_difficulty * ratio
    penalty_factor = 1.0 + beta * orphan_rate
    penalized_new = old_difficulty * ratio * penalty_factor

    return {
        'standard_new_difficulty': float(standard_new),
        'penalized_new_difficulty': float(penalized_new),
        'penalty_factor': float(penalty_factor),
        'orphan_rate': float(orphan_rate),
        'beta': float(beta),
        'standard_change_pct': float((standard_new - old_difficulty) / old_difficulty * 100),
        'penalized_change_pct': float((penalized_new - old_difficulty) / old_difficulty * 100),
        'exploit_neutralized': penalized_new >= old_difficulty,
    }
