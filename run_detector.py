"""
Main Runner — Detection Engine Evaluation (Module 3)
======================================================

Evaluates the selfish mining detector over simulated scenarios:
- Attack detection rate (Recall target > 80%)
- False positive rate (FPR target < 5%)
- Precision and F1 score

Usage:
    python run_detector.py [--quick] [--full]
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.detector import Detector, DetectorEvaluator


def run_detector_evaluation(quick: bool = False):
    """Run detector evaluation."""
    print("=" * 60)
    print("  DETECTION ENGINE EVALUATION — Module 3")
    print("=" * 60)

    # Configuration
    n_scenarios = 20 if quick else 100
    n_blocks = 5000 if quick else 10000

    print(f"\n  Config: {n_scenarios} scenarios × {n_blocks:,} blocks each")
    print(f"  Half attack, half honest\n")

    detector = Detector(
        window_size=1000,
        z_threshold=3.0,
        burst_threshold=3,
        network_ping_time=10.0,
        warmup_blocks=500,
    )

    evaluator = DetectorEvaluator(
        detector=detector,
        num_scenarios=n_scenarios,
        blocks_per_scenario=n_blocks,
        seed=42,
    )

    def progress(current, total):
        pct = current / total * 100
        print(f"  [{pct:5.1f}%] Scenario {current}/{total}", end='\r')

    result = evaluator.evaluate(progress_callback=progress)
    print("\n")
    print(result.summary())

    print(f"\n{'=' * 60}")
    print("  DETECTOR EVALUATION COMPLETE")
    print("=" * 60)


if __name__ == "__main__":
    quick = "--quick" in sys.argv
    run_detector_evaluation(quick=quick)
