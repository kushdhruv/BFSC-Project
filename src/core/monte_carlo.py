"""
Monte Carlo Simulation Engine
===============================

Runs multiple independent simulation episodes and aggregates results
with rigorous statistical reporting.

Statistical Framework:
    - N independent episodes (default: 50)
    - Each episode: K block discoveries (default: 100,000)
    - Report: mean ± σ for all metrics
    - 95% CI: mean ± 1.96 × (σ / √N)
    - Convergence check: relative standard error < threshold

This directly implements the Monte Carlo methodology from PROJECT.md:
    "50 iterations × 100K blocks, reporting mean ± 1.96σ/√n"

Reference: Standard Monte Carlo CI estimation.
"""

from __future__ import annotations
import numpy as np
from dataclasses import dataclass, field
from typing import Optional, Callable
from concurrent.futures import ProcessPoolExecutor
import time

from src.core.environment import Environment, SimulationMetrics
from src.core.strategies import Strategy


@dataclass
class SimulationResult:
    """Aggregated results from Monte Carlo simulation.

    Contains both the raw per-episode data and computed statistics.

    Attributes:
        alpha: Attacker hashrate fraction used.
        gamma: Network connectivity advantage used.
        strategy_name: Name of the strategy tested.
        num_episodes: Number of independent episodes (N).
        blocks_per_episode: Blocks simulated per episode (K).
        revenues: Array of per-episode attacker revenues.
        orphan_rates: Array of per-episode orphan rates.
        mean_revenue: Mean attacker relative revenue across episodes.
        std_revenue: Standard deviation of revenues.
        ci_lower: Lower bound of 95% CI.
        ci_upper: Upper bound of 95% CI.
        mean_orphan_rate: Mean orphan rate.
        std_orphan_rate: Std dev of orphan rate.
        elapsed_seconds: Wall-clock time for the simulation.
        seed: Base seed used (for reproducibility).
    """
    alpha: float
    gamma: float
    strategy_name: str
    num_episodes: int
    blocks_per_episode: int
    revenues: np.ndarray
    orphan_rates: np.ndarray
    mean_revenue: float = 0.0
    std_revenue: float = 0.0
    ci_lower: float = 0.0
    ci_upper: float = 0.0
    ci_margin: float = 0.0
    mean_orphan_rate: float = 0.0
    std_orphan_rate: float = 0.0
    elapsed_seconds: float = 0.0
    seed: Optional[int] = None

    # Per-episode detailed metrics
    max_private_chains: np.ndarray = field(default_factory=lambda: np.array([]))
    total_forks: np.ndarray = field(default_factory=lambda: np.array([]))
    override_counts: np.ndarray = field(default_factory=lambda: np.array([]))
    match_counts: np.ndarray = field(default_factory=lambda: np.array([]))

    def __post_init__(self):
        if len(self.revenues) > 0:
            self.mean_revenue = float(np.mean(self.revenues))
            self.std_revenue = float(np.std(self.revenues, ddof=1))
            n = len(self.revenues)
            # 95% CI: mean ± 1.96 × σ/√n
            self.ci_margin = 1.96 * self.std_revenue / np.sqrt(n)
            self.ci_lower = self.mean_revenue - self.ci_margin
            self.ci_upper = self.mean_revenue + self.ci_margin
            self.mean_orphan_rate = float(np.mean(self.orphan_rates))
            self.std_orphan_rate = float(np.std(self.orphan_rates, ddof=1))

    @property
    def relative_standard_error(self) -> float:
        """RSE = (σ/√n) / mean — measures convergence."""
        if self.mean_revenue == 0:
            return float('inf')
        n = len(self.revenues)
        se = self.std_revenue / np.sqrt(n)
        return se / abs(self.mean_revenue)

    @property
    def is_profitable(self) -> bool:
        """Check if strategy revenue exceeds honest mining (REV > α)."""
        return self.ci_lower > self.alpha

    @property
    def profit_margin(self) -> float:
        """Excess revenue over honest mining: REV - α."""
        return self.mean_revenue - self.alpha

    def summary(self) -> str:
        """Human-readable summary of results."""
        profitable = "✅ YES" if self.is_profitable else "❌ NO"
        return (
            f"═══════════════════════════════════════════════\n"
            f"  Monte Carlo Results: {self.strategy_name}\n"
            f"═══════════════════════════════════════════════\n"
            f"  Parameters:  α={self.alpha:.3f}, γ={self.gamma:.3f}\n"
            f"  Episodes:    {self.num_episodes} × {self.blocks_per_episode:,} blocks\n"
            f"  ─────────────────────────────────────────────\n"
            f"  Revenue (REV):  {self.mean_revenue:.6f} ± {self.std_revenue:.6f}\n"
            f"  95% CI:         [{self.ci_lower:.6f}, {self.ci_upper:.6f}]\n"
            f"  Profit margin:  {self.profit_margin:+.6f}\n"
            f"  Profitable:     {profitable}\n"
            f"  ─────────────────────────────────────────────\n"
            f"  Orphan rate:    {self.mean_orphan_rate:.6f} ± {self.std_orphan_rate:.6f}\n"
            f"  RSE:            {self.relative_standard_error:.6f}\n"
            f"  Wall time:      {self.elapsed_seconds:.1f}s\n"
            f"═══════════════════════════════════════════════"
        )


class MonteCarloEngine:
    """Monte Carlo simulation engine with statistical rigor.

    Runs N independent episodes of the selfish mining MDP and computes
    aggregated statistics with confidence intervals.

    Args:
        alpha: Attacker hashrate fraction.
        gamma: Network connectivity advantage.
        num_episodes: Number of independent simulation runs (N). Default: 50.
        blocks_per_episode: Block discoveries per episode (K). Default: 100,000.
        base_seed: Base random seed. Episode i uses seed = base_seed + i.

    Example:
        >>> engine = MonteCarloEngine(alpha=0.33, gamma=0.0, base_seed=42)
        >>> result = engine.run(SM1Strategy())
        >>> print(result.summary())
    """

    def __init__(
        self,
        alpha: float,
        gamma: float = 0.0,
        num_episodes: int = 50,
        blocks_per_episode: int = 100_000,
        base_seed: Optional[int] = None,
    ):
        self.alpha = alpha
        self.gamma = gamma
        self.num_episodes = num_episodes
        self.blocks_per_episode = blocks_per_episode
        self.base_seed = base_seed

    def _run_single_episode(
        self, strategy: Strategy, episode_idx: int
    ) -> SimulationMetrics:
        """Run a single episode with deterministic seeding."""
        seed = (
            self.base_seed + episode_idx
            if self.base_seed is not None
            else None
        )
        env = Environment(
            alpha=self.alpha,
            gamma=self.gamma,
            seed=seed,
        )
        return env.run_episode(
            strategy=strategy,
            num_blocks=self.blocks_per_episode,
            record_log=False,
        )

    def run(
        self,
        strategy: Strategy,
        progress_callback: Optional[Callable[[int, int], None]] = None,
    ) -> SimulationResult:
        """Run full Monte Carlo simulation.

        Args:
            strategy: Mining strategy for the attacker.
            progress_callback: Optional callback(current, total) for progress updates.

        Returns:
            SimulationResult with aggregated statistics and CIs.
        """
        start_time = time.time()

        revenues = np.zeros(self.num_episodes)
        orphan_rates = np.zeros(self.num_episodes)
        max_private_chains = np.zeros(self.num_episodes)
        total_forks = np.zeros(self.num_episodes)
        override_counts = np.zeros(self.num_episodes)
        match_counts = np.zeros(self.num_episodes)

        for i in range(self.num_episodes):
            metrics = self._run_single_episode(strategy, i)
            revenues[i] = metrics.attacker_revenue
            orphan_rates[i] = metrics.orphan_rate
            max_private_chains[i] = metrics.max_private_chain
            total_forks[i] = metrics.total_forks
            override_counts[i] = metrics.override_actions
            match_counts[i] = metrics.match_actions

            if progress_callback:
                progress_callback(i + 1, self.num_episodes)

        elapsed = time.time() - start_time

        return SimulationResult(
            alpha=self.alpha,
            gamma=self.gamma,
            strategy_name=strategy.name,
            num_episodes=self.num_episodes,
            blocks_per_episode=self.blocks_per_episode,
            revenues=revenues,
            orphan_rates=orphan_rates,
            max_private_chains=max_private_chains,
            total_forks=total_forks,
            override_counts=override_counts,
            match_counts=match_counts,
            elapsed_seconds=elapsed,
            seed=self.base_seed,
        )

    def parameter_sweep(
        self,
        strategy_factory: Callable[[float, float], Strategy],
        alpha_range: np.ndarray,
        gamma_values: list[float] | None = None,
        progress_callback: Optional[Callable[[int, int], None]] = None,
    ) -> list[SimulationResult]:
        """Run Monte Carlo across a grid of α values.

        Args:
            strategy_factory: Callable(alpha, gamma) -> Strategy.
            alpha_range: Array of α values to sweep.
            gamma_values: List of γ values (default: [0.0]).
            progress_callback: Optional progress callback.

        Returns:
            List of SimulationResult, one per (α, γ) pair.
        """
        if gamma_values is None:
            gamma_values = [self.gamma]

        results = []
        total = len(alpha_range) * len(gamma_values)
        count = 0

        for gamma in gamma_values:
            for alpha in alpha_range:
                engine = MonteCarloEngine(
                    alpha=alpha,
                    gamma=gamma,
                    num_episodes=self.num_episodes,
                    blocks_per_episode=self.blocks_per_episode,
                    base_seed=self.base_seed,
                )
                strategy = strategy_factory(alpha, gamma)
                result = engine.run(strategy)
                results.append(result)
                count += 1

                if progress_callback:
                    progress_callback(count, total)

        return results
