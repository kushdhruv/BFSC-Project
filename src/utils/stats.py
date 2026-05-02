"""
Statistical Utility Functions
===============================

Shared statistical computations for Monte Carlo analysis.
"""

from __future__ import annotations
import numpy as np
from typing import Optional


def compute_ci(
    data: np.ndarray,
    confidence: float = 0.95,
) -> tuple[float, float, float, float]:
    """Compute mean and confidence interval.

    Args:
        data: Array of observations.
        confidence: Confidence level (default 0.95).

    Returns:
        (mean, std, ci_lower, ci_upper)
    """
    n = len(data)
    mean = float(np.mean(data))
    std = float(np.std(data, ddof=1))

    # Z-value for confidence level
    from scipy import stats
    z = stats.norm.ppf((1 + confidence) / 2)

    margin = z * std / np.sqrt(n)
    return mean, std, mean - margin, mean + margin


def format_ci(
    mean: float, std: float, ci_lower: float, ci_upper: float
) -> str:
    """Format CI as a readable string."""
    return f"{mean:.6f} ± {std:.6f} (95% CI: [{ci_lower:.6f}, {ci_upper:.6f}])"


def summarize_results(results: list, label: str = "Results") -> str:
    """Create a formatted summary table from a list of simulation results."""
    lines = [f"\n{'='*60}", f"  {label}", f"{'='*60}"]
    for r in results:
        profitable = "✅" if hasattr(r, 'is_profitable') and r.is_profitable else "❌"
        rev = r.mean_revenue if hasattr(r, 'mean_revenue') else r.get('mean_revenue', 0)
        alpha = r.alpha if hasattr(r, 'alpha') else r.get('alpha', 0)
        lines.append(
            f"  α={alpha:.3f}: REV={rev:.6f} {profitable}"
        )
    lines.append(f"{'='*60}")
    return "\n".join(lines)
