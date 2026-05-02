"""
Parameter Sweep Engine for Delay Analysis
===========================================

Runs systematic parameter sweeps over (α, delay) grid to generate
the data needed for hypothesis validation:

H1: Plot REV vs delay for fixed α → show monotonic increase
H2: Identify minimum delay where α < 0.1 becomes profitable

Generates structured data for:
- 3D surface plots: REV = f(α, delay)
- 2D heatmaps: profitability boundary
- Effective hashrate curves: α_eff = f(α, delay)
"""

from __future__ import annotations
import numpy as np
import pandas as pd
from dataclasses import dataclass, field
from typing import Optional, Callable
import time

from src.delay.simulator import DelaySimulator, DelayConfig


@dataclass
class SweepResult:
    """Structured results from a parameter sweep.

    Contains a pandas DataFrame with one row per (α, delay) configuration,
    plus metadata about the sweep parameters.
    """
    data: pd.DataFrame          # Columns: alpha, delay_ah, mean_rev, std_rev, ci_lower, ci_upper, ...
    alpha_range: np.ndarray
    delay_range: np.ndarray
    gamma: float
    num_episodes: int
    blocks_per_episode: int
    elapsed_seconds: float = 0.0

    def get_revenue_matrix(self) -> np.ndarray:
        """Reshape revenues into a 2D matrix for surface/heatmap plots.

        Returns:
            2D array of shape (len(alpha_range), len(delay_range))
        """
        n_alpha = len(self.alpha_range)
        n_delay = len(self.delay_range)
        matrix = np.zeros((n_alpha, n_delay))

        for i, alpha in enumerate(self.alpha_range):
            for j, delay in enumerate(self.delay_range):
                row = self.data[
                    (np.abs(self.data['alpha'] - alpha) < 1e-6) &
                    (np.abs(self.data['delay_ah'] - delay) < 1e-6)
                ]
                if len(row) > 0:
                    matrix[i, j] = row['mean_revenue'].values[0]

        return matrix

    def get_profitability_boundary(self) -> pd.DataFrame:
        """Find the boundary where REV crosses α (profitability threshold).

        Returns:
            DataFrame with columns: alpha, min_delay_for_profit
        """
        boundaries = []
        for alpha in self.alpha_range:
            alpha_data = self.data[
                np.abs(self.data['alpha'] - alpha) < 1e-6
            ].sort_values('delay_ah')

            # Find first delay where mean_revenue > alpha
            profitable = alpha_data[alpha_data['mean_revenue'] > alpha + 1e-6]
            if len(profitable) > 0:
                min_delay = profitable['delay_ah'].values[0]
            else:
                min_delay = np.inf

            boundaries.append({'alpha': alpha, 'min_delay_for_profit': min_delay})

        return pd.DataFrame(boundaries)

    def get_effective_hashrate_data(self) -> pd.DataFrame:
        """Extract α_eff = f(α, delay) data.

        α_eff is defined as the attacker's effective hashrate:
            α_eff = REV (the actual relative revenue achieved)

        The ratio α_eff / α represents the delay amplification factor.
        """
        df = self.data.copy()
        df['alpha_eff'] = df['mean_revenue']
        df['amplification'] = df['alpha_eff'] / df['alpha']
        return df[['alpha', 'delay_ah', 'alpha_eff', 'amplification']]


class DelaySweepEngine:
    """Runs parameter sweeps over (α, delay) grid.

    Generates structured data for hypothesis validation and visualization.

    Args:
        alpha_range: Array of α values. Default: np.arange(0.01, 0.41, 0.01)
        delay_range: Array of delay values (seconds). Default: np.linspace(0, 2.0, 21)
        gamma: Network advantage parameter.
        num_episodes: Monte Carlo episodes per configuration.
        blocks_per_episode: Blocks per episode.
        base_seed: Base random seed.

    Example:
        >>> sweep = DelaySweepEngine(
        ...     alpha_range=np.arange(0.05, 0.35, 0.05),
        ...     delay_range=np.linspace(0, 1.0, 11),
        ...     num_episodes=20, blocks_per_episode=50000
        ... )
        >>> result = sweep.run()
        >>> print(result.data.head())
    """

    def __init__(
        self,
        alpha_range: Optional[np.ndarray] = None,
        delay_range: Optional[np.ndarray] = None,
        gamma: float = 0.0,
        num_episodes: int = 20,
        blocks_per_episode: int = 50_000,
        base_seed: Optional[int] = None,
    ):
        self.alpha_range = alpha_range if alpha_range is not None else np.arange(0.05, 0.41, 0.05)
        self.delay_range = delay_range if delay_range is not None else np.linspace(0, 2.0, 11)
        self.gamma = gamma
        self.num_episodes = num_episodes
        self.blocks_per_episode = blocks_per_episode
        self.base_seed = base_seed

    def run(
        self,
        progress_callback: Optional[Callable[[int, int, float, float], None]] = None,
    ) -> SweepResult:
        """Execute the full parameter sweep.

        Args:
            progress_callback: Optional callback(current, total, alpha, delay).

        Returns:
            SweepResult with structured data.
        """
        start_time = time.time()
        total_configs = len(self.alpha_range) * len(self.delay_range)
        results_rows = []
        count = 0

        for alpha in self.alpha_range:
            for delay in self.delay_range:
                config = DelayConfig(
                    alpha=float(alpha),
                    gamma=self.gamma,
                    delay_ah=float(delay),
                    total_blocks=self.blocks_per_episode,
                    seed=self.base_seed,
                )
                sim = DelaySimulator(config)
                mc_result = sim.run_monte_carlo(
                    num_episodes=self.num_episodes
                )

                results_rows.append({
                    'alpha': float(alpha),
                    'delay_ah': float(delay),
                    'gamma': self.gamma,
                    'mean_revenue': mc_result['mean_revenue'],
                    'std_revenue': mc_result['std_revenue'],
                    'ci_lower': mc_result['ci_lower'],
                    'ci_upper': mc_result['ci_upper'],
                    'ci_margin': mc_result['ci_margin'],
                    'mean_orphan_rate': mc_result['mean_orphan_rate'],
                    'effective_hashrate': mc_result['effective_hashrate'],
                    'profitable': mc_result['mean_revenue'] > float(alpha),
                })

                count += 1
                if progress_callback:
                    progress_callback(count, total_configs, float(alpha), float(delay))

        elapsed = time.time() - start_time

        df = pd.DataFrame(results_rows)

        return SweepResult(
            data=df,
            alpha_range=self.alpha_range,
            delay_range=self.delay_range,
            gamma=self.gamma,
            num_episodes=self.num_episodes,
            blocks_per_episode=self.blocks_per_episode,
            elapsed_seconds=elapsed,
        )
