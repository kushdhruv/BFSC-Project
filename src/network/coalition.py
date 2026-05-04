"""
Multi-Pool Selfish Mining Coalition Simulator
===============================================

Models the scenario where multiple sub-threshold mining pools covertly
collude to execute a joint selfish mining strategy.

Key insight from Gap 2 of Sapirshtein et al.:
    Individual pools with alpha_i < threshold cannot profitably selfish-mine.
    But a coalition with sum(alpha_i) > threshold CAN, and they split rewards
    proportional to their contribution (Shapley-value inspired).

This module includes:
    - Closed-form SM1 revenue formula (Eyal & Sirer 2014)
    - Coordination bias q_c (exponential decay penalty for coalition sync delay)
    - Break-even delay d* computation
    - Shapley value fair revenue distribution
    - Profit region heatmap generation
    - Monte Carlo coalition simulation
    - Forensic collusion detector
"""

from __future__ import annotations
import numpy as np
from dataclasses import dataclass, field
from typing import Optional


# ─── Analytical Functions (Closed-Form) ───────────────────────────────────────

def selfish_mining_revenue_sm1(alpha: float, gamma: float) -> float:
    """Closed-form SM1 revenue from Eyal & Sirer (2014).

    REV_SM1 = (α(1-α)²(4α + γ(1-2α)) - α³) / (1 - α(1 + (2-α)α))

    Args:
        alpha: Attacker's hashrate fraction (0, 0.5).
        gamma: Propagation advantage [0, 1].

    Returns:
        Relative revenue in [0, 1].
    """
    if alpha <= 0 or alpha >= 0.5:
        return float(alpha)
    a, g = alpha, gamma
    num = a * (1 - a) ** 2 * (4 * a + g * (1 - 2 * a)) - a ** 3
    den = 1 - a * (1 + (2 - a) * a)
    if abs(den) < 1e-12:
        return float(alpha)
    return float(max(0.0, min(1.0, num / den)))


def profit_threshold(gamma: float) -> float:
    """Binary search for minimum α where SM1 revenue exceeds α.

    Args:
        gamma: Propagation advantage [0, 1].

    Returns:
        Profit threshold α̂(γ).
    """
    lo, hi = 0.01, 0.499
    for _ in range(60):
        mid = (lo + hi) / 2
        if selfish_mining_revenue_sm1(mid, gamma) > mid:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def compute_qc(alpha_c: float, lambda_rate_hr: float, d_int: float) -> float:
    """Coordination bias q꜀ = exp(-(1-α꜀)·(λ/3600)·d_int).

    Models the penalty of internal synchronization delay between
    colluding pools. Higher d_int → lower q꜀ → less effective coalition.

    Args:
        alpha_c: Combined coalition hashrate.
        lambda_rate_hr: Network block rate in blocks/hour (default 6).
        d_int: Internal sync delay in seconds.

    Returns:
        Coordination bias q꜀ in [0, 1].
    """
    return float(np.exp(-(1 - alpha_c) * (lambda_rate_hr / 3600) * d_int))


def coalition_revenue_analytical(
    alpha1: float, alpha2: float, gamma: float, qc: float
) -> float:
    """Analytical coalition revenue with q꜀ coordination penalty.

    Revenue uses effective γ_eff = γ·q꜀, then scaled by q꜀ again
    for coordination overhead (double penalty).

    Args:
        alpha1: Pool 1 hashrate.
        alpha2: Pool 2 hashrate.
        gamma: Propagation advantage.
        qc: Coordination bias.

    Returns:
        Coalition relative revenue.
    """
    alpha_c = alpha1 + alpha2
    if alpha_c >= 1.0 or alpha_c <= 0.0:
        return 0.0
    gamma_eff = gamma * qc
    raw = selfish_mining_revenue_sm1(alpha_c, gamma_eff)
    return raw * qc


def shapley_values(
    alpha1: float, alpha2: float, gamma: float, qc: float
) -> tuple[float, float]:
    """Shapley value for fair revenue distribution in 2-pool coalition.

    φ_i = ½[v({P₁,P₂}) + v({Pᵢ}) - v({Pⱼ})]

    Returns:
        (phi1, phi2) — Shapley allocations.
    """
    v_c = coalition_revenue_analytical(alpha1, alpha2, gamma, qc)
    v1 = selfish_mining_revenue_sm1(alpha1, gamma) * qc
    v2 = selfish_mining_revenue_sm1(alpha2, gamma) * qc
    phi1 = 0.5 * (v_c + v1 - v2)
    phi2 = 0.5 * (v_c + v2 - v1)
    return max(0.0, phi1), max(0.0, phi2)


def find_dstar(
    alpha1: float, alpha2: float, gamma: float, lambda_rate_hr: float
) -> float:
    """Find break-even delay d* where coalition becomes unprofitable.

    Searches for d_int where REV꜀(α꜀, γ·q꜀(d)) ≤ α꜀.

    Returns:
        d* in seconds, or 3600.0 if always profitable.
    """
    alpha_c = alpha1 + alpha2
    for d in range(3601):
        qc = compute_qc(alpha_c, lambda_rate_hr, d)
        rev = coalition_revenue_analytical(alpha1, alpha2, gamma, qc)
        if rev <= alpha_c:
            return float(d)
    return 3600.0


def generate_profit_heatmap_data(
    gamma: float, lambda_rate_hr: float, d_int: float, step: float = 0.03
) -> dict:
    """Generate profit region data for (α₁ × α₂) scatter heatmap.

    Returns:
        Dict with 'profitable' and 'unprofitable' lists of {alpha1, alpha2, revenue}.
    """
    profitable = []
    unprofitable = []
    for a1 in np.arange(0.02, 0.40, step):
        for a2 in np.arange(0.02, 0.40, step):
            if a1 + a2 >= 0.5:
                continue
            qc = compute_qc(a1 + a2, lambda_rate_hr, d_int)
            rev = coalition_revenue_analytical(float(a1), float(a2), gamma, qc)
            pt = (float(a1), float(a2))
            if rev > a1 + a2:
                profitable.append(pt)
            else:
                unprofitable.append(pt)
    return {'profitable': profitable, 'unprofitable': unprofitable}


def analyze_optimal_coalition_size(
    alpha_base: float, gamma: float, lambda_rate_hr: float, d_hop: float, max_n: int = 50
) -> list[dict]:
    """Analyze coalition profitability as the number of pools (N) scales.
    
    Assumes a linear gossip delay scaling: d_int(N) = d_hop * (N - 1).
    Calculates the exact proportional Net Profit for each pool as N increases.
    
    Returns a list of dicts with metrics per N.
    """
    results = []
    for n in range(1, max_n + 1):
        alpha_c = alpha_base * n
        if alpha_c >= 0.5:
            break
            
        if n == 1:
            rev_c = selfish_mining_revenue_sm1(alpha_c, gamma)
            d_int = 0.0
            qc = 1.0
        else:
            d_int = d_hop * (n - 1)
            qc = compute_qc(alpha_c, lambda_rate_hr, d_int)
            # Use symmetric pool assumption for analytical formula
            rev_c = coalition_revenue_analytical(alpha_base, alpha_base * (n - 1), gamma, qc)
            
        rev_per_pool = rev_c / n
        net_profit = rev_per_pool - alpha_base
        
        results.append({
            'n_pools': n,
            'alpha_c': alpha_c,
            'd_int': d_int,
            'qc': qc,
            'rev_c': rev_c,
            'rev_per_pool': rev_per_pool,
            'net_profit': net_profit,
            'is_profitable': net_profit > 0
        })
        
    return results


# ─── Dataclasses ──────────────────────────────────────────────────────────────

@dataclass
class CoalitionConfig:
    """Configuration for multi-pool coalition simulation.

    Attributes:
        pool_hashrates: List of hashrate fractions for each pool.
        gamma: Network connectivity advantage [0, 1].
        d_int: Internal sync delay between pools (seconds).
        lambda_rate_hr: Network block rate (blocks/hour, default 6).
        total_blocks: Number of main-chain blocks per episode.
        seed: Random seed for reproducibility.
    """
    pool_hashrates: list[float] = field(default_factory=lambda: [0.15, 0.10])
    gamma: float = 0.0
    d_int: float = 10.0
    lambda_rate_hr: float = 6.0
    total_blocks: int = 50_000
    seed: Optional[int] = None

    @property
    def combined_alpha(self) -> float:
        return sum(self.pool_hashrates)

    @property
    def num_pools(self) -> int:
        return len(self.pool_hashrates)

    @property
    def qc(self) -> float:
        """Coordination bias based on internal sync delay."""
        return compute_qc(self.combined_alpha, self.lambda_rate_hr, self.d_int)

    def __post_init__(self):
        if self.combined_alpha >= 0.5:
            raise ValueError(
                f"Combined alpha must be < 0.5, got {self.combined_alpha}"
            )
        if any(a <= 0 for a in self.pool_hashrates):
            raise ValueError("All pool hashrates must be positive")


@dataclass
class CoalitionResult:
    """Results from coalition simulation."""
    config: CoalitionConfig
    coalition_revenue: float = 0.0
    honest_revenue: float = 0.0
    per_pool_revenue: list = field(default_factory=list)
    per_pool_profit_margin: list = field(default_factory=list)
    is_profitable: bool = False
    total_blocks_mined: int = 0
    forks_caused: int = 0
    qc_used: float = 1.0
    gamma_eff: float = 0.0
    analytical_revenue: float = 0.0
    analytical_dstar: float = 0.0


# ─── Simulator ────────────────────────────────────────────────────────────────

class CoalitionSimulator:
    """Simulates a multi-pool selfish mining coalition with q꜀ penalty.

    The coalition shares a private chain state and coordinates publish/match
    decisions. Revenue is split proportional to each pool's contribution.
    The coordination bias q꜀ penalizes match probability.
    """

    def __init__(self, config: CoalitionConfig):
        self.config = config
        self._rng = np.random.default_rng(config.seed)

    def run(self) -> CoalitionResult:
        """Execute the coalition simulation with q꜀ coordination penalty."""
        alpha_c = self.config.combined_alpha
        gamma = self.config.gamma
        qc = self.config.qc
        gamma_eff = gamma * qc
        target = self.config.total_blocks

        result = CoalitionResult(config=self.config)
        result.qc_used = qc
        result.gamma_eff = gamma_eff

        # Compute analytical results
        if self.config.num_pools >= 2:
            a1, a2 = self.config.pool_hashrates[0], self.config.pool_hashrates[1]
            result.analytical_revenue = coalition_revenue_analytical(
                a1, a2, gamma, qc
            )
            result.analytical_dstar = find_dstar(
                a1, a2, gamma, self.config.lambda_rate_hr
            )

        # SM1-style state machine with combined hashrate
        la = 0
        lh = 0
        coalition_blocks = 0
        honest_blocks = 0
        forks = 0
        main_height = 0

        while main_height < target:
            is_coalition = self._rng.random() < alpha_c

            if is_coalition:
                la += 1
                if la > lh:
                    publish = lh + 1
                    coalition_blocks += publish
                    main_height += publish
                    if lh > 0:
                        forks += 1
                    la -= publish
                    lh = 0
                elif la == lh and la > 0:
                    # Match: use gamma_eff (penalized by q꜀)
                    if self._rng.random() < gamma_eff:
                        coalition_blocks += la
                        main_height += la
                    else:
                        honest_blocks += lh
                        main_height += lh
                    forks += 1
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
                    main_height += lh
                    la = 0
                    lh = 0

        total = coalition_blocks + honest_blocks
        result.coalition_revenue = coalition_blocks / total if total > 0 else 0
        result.honest_revenue = honest_blocks / total if total > 0 else 0
        result.total_blocks_mined = total
        result.forks_caused = forks

        # Split coalition revenue proportionally
        per_pool = []
        per_pool_margin = []
        for alpha_i in self.config.pool_hashrates:
            share = alpha_i / alpha_c
            pool_rev = result.coalition_revenue * share
            per_pool.append(pool_rev)
            per_pool_margin.append(pool_rev - alpha_i)

        result.per_pool_revenue = per_pool
        result.per_pool_profit_margin = per_pool_margin
        result.is_profitable = all(m > 0 for m in per_pool_margin)

        return result

    def run_monte_carlo(self, num_episodes: int = 20) -> dict:
        """Run multiple episodes and aggregate."""
        revenues = []
        per_pool_revs = [[] for _ in range(self.config.num_pools)]
        all_profitable = 0

        for i in range(num_episodes):
            cfg = CoalitionConfig(
                pool_hashrates=list(self.config.pool_hashrates),
                gamma=self.config.gamma,
                d_int=self.config.d_int,
                lambda_rate_hr=self.config.lambda_rate_hr,
                total_blocks=self.config.total_blocks,
                seed=(self.config.seed + i) if self.config.seed else None,
            )
            sim = CoalitionSimulator(cfg)
            res = sim.run()
            revenues.append(res.coalition_revenue)
            for j, rev in enumerate(res.per_pool_revenue):
                per_pool_revs[j].append(rev)
            if res.is_profitable:
                all_profitable += 1

        revenues = np.array(revenues)
        return {
            'mean_coalition_revenue': float(np.mean(revenues)),
            'std_coalition_revenue': float(np.std(revenues, ddof=1)),
            'per_pool_mean_revenue': [float(np.mean(r)) for r in per_pool_revs],
            'per_pool_std_revenue': [float(np.std(r, ddof=1)) for r in per_pool_revs],
            'profitable_fraction': all_profitable / num_episodes,
            'combined_alpha': self.config.combined_alpha,
            'individual_alphas': list(self.config.pool_hashrates),
        }


# ─── Forensic Collusion Detector ──────────────────────────────────────────────

def detect_collusion(block_timestamps: dict[str, list[float]],
                     lag_window: float = 30.0,
                     correlation_threshold: float = 0.3) -> dict:
    """Forensic collusion detector using cross-correlation analysis.

    Analyzes block release timestamps from multiple pools to detect
    statistically significant temporal correlations that indicate
    coordinated private chain sharing.

    Args:
        block_timestamps: Dict mapping pool_name -> list of block timestamps.
        lag_window: Maximum time lag (seconds) to check for correlation.
        correlation_threshold: Correlation above this is flagged.

    Returns:
        Dict with correlation matrix and flagged pairs.
    """
    pool_names = list(block_timestamps.keys())
    n_pools = len(pool_names)
    corr_matrix = np.zeros((n_pools, n_pools))
    flagged_pairs = []

    for i in range(n_pools):
        for j in range(i + 1, n_pools):
            ts_i = np.array(block_timestamps[pool_names[i]])
            ts_j = np.array(block_timestamps[pool_names[j]])

            # Count near-simultaneous releases within lag_window
            coincidences = 0
            for t in ts_i:
                diffs = np.abs(ts_j - t)
                coincidences += np.sum(diffs < lag_window)

            # Normalize by expected under independence
            expected = len(ts_i) * len(ts_j) * (2 * lag_window) / max(
                ts_i.max(), ts_j.max()
            )
            expected = max(expected, 1.0)
            correlation = (coincidences - expected) / expected

            corr_matrix[i][j] = correlation
            corr_matrix[j][i] = correlation

            if correlation > correlation_threshold:
                flagged_pairs.append({
                    'pool_a': pool_names[i],
                    'pool_b': pool_names[j],
                    'correlation': float(correlation),
                    'coincidences': int(coincidences),
                    'expected': float(expected),
                    'suspicious': True,
                })

    return {
        'correlation_matrix': corr_matrix.tolist(),
        'pool_names': pool_names,
        'flagged_pairs': flagged_pairs,
        'collusion_detected': len(flagged_pairs) > 0,
    }
