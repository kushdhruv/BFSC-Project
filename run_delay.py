"""
Main Runner — Delay Analysis (Module 2)
==========================================

Validates H1 and H2 through parameter sweeps:
- H1: REV monotonically increases with delay for fixed α
- H2: Small miners (α < 0.1) become profitable under sufficient delay

Generates:
- 3D surface plot: REV = f(α, delay)
- 2D heatmap: profitability boundary
- α_eff curves

Usage:
    python run_delay.py [--quick] [--full]
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
from src.delay import DelaySweepEngine
from src.utils.plotting import create_heatmap, create_3d_surface, PlotConfig


def run_delay_analysis(quick: bool = False):
    """Run delay impact analysis and hypothesis validation."""
    print("=" * 60)
    print("  DELAY IMPACT ANALYSIS — Module 2 (Research Core)")
    print("  Validating H1 and H2")
    print("=" * 60)

    # Configuration
    if quick:
        alpha_range = np.arange(0.05, 0.36, 0.05)
        delay_range = np.linspace(0, 1.0, 6)
        n_episodes = 5
        n_blocks = 10_000
    else:
        alpha_range = np.arange(0.05, 0.41, 0.05)
        delay_range = np.linspace(0, 2.0, 11)
        n_episodes = 20
        n_blocks = 50_000

    print(f"\n  Config: {n_episodes} episodes × {n_blocks:,} blocks")
    print(f"  Alpha: {alpha_range[0]:.2f} to {alpha_range[-1]:.2f} ({len(alpha_range)} values)")
    print(f"  Delay: {delay_range[0]:.1f}s to {delay_range[-1]:.1f}s ({len(delay_range)} values)")
    print(f"  Total configs: {len(alpha_range) * len(delay_range)}\n")

    # Run sweep
    sweep = DelaySweepEngine(
        alpha_range=alpha_range,
        delay_range=delay_range,
        gamma=0.0,
        num_episodes=n_episodes,
        blocks_per_episode=n_blocks,
        base_seed=42,
    )

    def progress(current, total, alpha, delay):
        pct = current / total * 100
        print(f"  [{pct:5.1f}%] α={alpha:.2f}, delay={delay:.2f}s", end='\r')

    result = sweep.run(progress_callback=progress)
    print(f"\n\n  Sweep completed in {result.elapsed_seconds:.1f}s")

    # Save raw data
    result.data.to_csv("results/data/delay_sweep.csv", index=False)
    print("  ✅ Saved: results/data/delay_sweep.csv")

    # === H1 Validation ===
    print(f"\n{'─' * 60}")
    print("  H1 VALIDATION: REV increases with delay for fixed α")
    print("─" * 60)

    for alpha in [0.10, 0.20, 0.30]:
        alpha_data = result.data[np.abs(result.data['alpha'] - alpha) < 1e-3]
        alpha_data = alpha_data.sort_values('delay_ah')
        revenues = alpha_data['mean_revenue'].values

        # Check monotonicity
        diffs = np.diff(revenues)
        monotonic_frac = np.sum(diffs > -0.001) / len(diffs) if len(diffs) > 0 else 0
        status = "✅ SUPPORTED" if monotonic_frac > 0.8 else "⚠️ PARTIAL"
        print(f"  α={alpha:.2f}: Monotonic={monotonic_frac:.0%} {status}")
        print(f"         REV(d=0)={revenues[0]:.4f} → REV(d=max)={revenues[-1]:.4f}")

    # === H2 Validation ===
    print(f"\n{'─' * 60}")
    print("  H2 VALIDATION: α < 0.1 profitable under delay")
    print("─" * 60)

    boundary = result.get_profitability_boundary()
    for _, row in boundary.iterrows():
        alpha = row['alpha']
        min_delay = row['min_delay_for_profit']
        if alpha <= 0.15:
            if min_delay < np.inf:
                print(f"  α={alpha:.2f}: Profitable at delay ≥ {min_delay:.2f}s ✅")
            else:
                print(f"  α={alpha:.2f}: Not profitable in tested range ❌")

    # === Generate Plots ===
    print(f"\n{'─' * 60}")
    print("  Generating plots...")

    rev_matrix = result.get_revenue_matrix()

    # Heatmap
    create_heatmap(
        rev_matrix, delay_range, alpha_range,
        title="Revenue Heatmap: REV = f(α, delay)",
        save_path="results/figures/delay_heatmap.png",
    )
    print("  ✅ Saved: results/figures/delay_heatmap.png")

    # 3D Surface
    create_3d_surface(
        alpha_range, delay_range, rev_matrix,
        title="Revenue Surface: REV = f(α, delay)",
        save_path="results/figures/delay_surface_3d.png",
    )
    print("  ✅ Saved: results/figures/delay_surface_3d.png")

    # Profitability boundary
    boundary.to_csv("results/data/profitability_boundary.csv", index=False)
    print("  ✅ Saved: results/data/profitability_boundary.csv")

    # α_eff data
    aeff = result.get_effective_hashrate_data()
    aeff.to_csv("results/data/effective_hashrate.csv", index=False)
    print("  ✅ Saved: results/data/effective_hashrate.csv")

    print(f"\n{'=' * 60}")
    print("  DELAY ANALYSIS COMPLETE")
    print("=" * 60)


if __name__ == "__main__":
    quick = "--quick" in sys.argv
    run_delay_analysis(quick=quick)
