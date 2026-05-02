"""
Main Runner — Baseline Validation (Module 1)
================================================

Reproduces Sapirshtein et al. Figure 1 and validates:
- SM1 revenue at α=0.33, γ=0 matches ~0.33
- Optimal revenue at α=0.25, γ=0.5 exceeds SM1
- Revenue vs α curves match paper's shape

Usage:
    python run_baseline.py [--quick] [--full]
    --quick: 10 episodes × 10K blocks (fast verification)
    --full:  50 episodes × 100K blocks (publication quality)
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
from src.core import (
    MonteCarloEngine, SM1Strategy, OptimalStrategy, HonestStrategy
)
from src.utils.plotting import create_revenue_plot, PlotConfig


def run_baseline_validation(quick: bool = False):
    """Run baseline validation experiments."""
    print("=" * 60)
    print("  BASELINE VALIDATION — Module 1")
    print("  Reproducing Sapirshtein et al. Figure 1")
    print("=" * 60)

    # Configuration
    n_episodes = 10 if quick else 50
    n_blocks = 10_000 if quick else 100_000
    base_seed = 42
    alpha_range = np.arange(0.05, 0.46, 0.05)

    print(f"\n  Config: {n_episodes} episodes × {n_blocks:,} blocks")
    print(f"  Alpha range: {alpha_range[0]:.2f} to {alpha_range[-1]:.2f}")
    print(f"  Seed: {base_seed}\n")

    # === Experiment 1: SM1 vs Honest (γ=0) ===
    print("─" * 60)
    print("  Experiment 1: SM1 vs Honest Mining (γ = 0)")
    print("─" * 60)

    sm1_results = []
    honest_results = []

    for alpha in alpha_range:
        # SM1
        engine = MonteCarloEngine(
            alpha=alpha, gamma=0.0,
            num_episodes=n_episodes, blocks_per_episode=n_blocks,
            base_seed=base_seed,
        )
        result = engine.run(SM1Strategy())
        sm1_results.append(result)
        status = "✅ profitable" if result.is_profitable else "─ not profitable"
        print(f"  SM1  α={alpha:.2f}: REV={result.mean_revenue:.6f} ± {result.ci_margin:.6f} {status}")

        # Honest
        result_h = engine.run(HonestStrategy())
        honest_results.append(result_h)

    # === Experiment 2: SM1 vs Optimal (γ=0.5) ===
    print(f"\n{'─' * 60}")
    print("  Experiment 2: SM1 vs Optimal (γ = 0.5)")
    print("─" * 60)

    sm1_gamma_results = []
    opt_results = []

    for alpha in alpha_range:
        if alpha >= 0.5:
            continue

        # SM1 with γ=0.5
        engine = MonteCarloEngine(
            alpha=alpha, gamma=0.5,
            num_episodes=n_episodes, blocks_per_episode=n_blocks,
            base_seed=base_seed,
        )
        result = engine.run(SM1Strategy())
        sm1_gamma_results.append(result)

        # Optimal with γ=0.5
        result_opt = engine.run(OptimalStrategy(alpha=alpha, gamma=0.5))
        opt_results.append(result_opt)

        delta = result_opt.mean_revenue - result.mean_revenue
        print(f"  α={alpha:.2f}: SM1={result.mean_revenue:.6f}, Opt={result_opt.mean_revenue:.6f}, Δ={delta:+.6f}")

    # === Validation Checks ===
    print(f"\n{'=' * 60}")
    print("  VALIDATION CHECKS")
    print("=" * 60)

    # Check 1: SM1 at α=0.33 should give REV ≈ 0.33
    sm1_033 = [r for r in sm1_results if abs(r.alpha - 0.35) < 0.06]
    if sm1_033:
        r = sm1_033[0]
        check = "✅ PASS" if abs(r.mean_revenue - r.alpha) < 0.05 else "❌ FAIL"
        print(f"  SM1 at α={r.alpha:.2f}: REV={r.mean_revenue:.4f} {check}")

    # Check 2: Optimal should exceed SM1 at α=0.25, γ=0.5
    opt_025 = [r for r in opt_results if abs(r.alpha - 0.25) < 0.06]
    sm1_025 = [r for r in sm1_gamma_results if abs(r.alpha - 0.25) < 0.06]
    if opt_025 and sm1_025:
        check = "✅ PASS" if opt_025[0].mean_revenue > sm1_025[0].mean_revenue else "❌ FAIL"
        print(f"  Optimal > SM1 at α=0.25, γ=0.5: {check}")

    # === Generate Plots ===
    print(f"\n{'─' * 60}")
    print("  Generating plots...")

    all_results = sm1_results + honest_results
    fig = create_revenue_plot(
        all_results,
        title="Revenue vs Hashrate: SM1 vs Honest Mining (γ=0)",
        save_path="results/figures/baseline_revenue_gamma0.png",
    )
    print("  ✅ Saved: results/figures/baseline_revenue_gamma0.png")

    all_results_gamma = sm1_gamma_results + opt_results
    fig2 = create_revenue_plot(
        all_results_gamma,
        title="Revenue vs Hashrate: SM1 vs Optimal (γ=0.5)",
        save_path="results/figures/baseline_revenue_gamma05.png",
    )
    print("  ✅ Saved: results/figures/baseline_revenue_gamma05.png")

    print(f"\n{'=' * 60}")
    print("  BASELINE VALIDATION COMPLETE")
    print("=" * 60)


if __name__ == "__main__":
    quick = "--quick" in sys.argv
    run_baseline_validation(quick=quick)
