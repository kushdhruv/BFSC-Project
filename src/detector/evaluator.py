"""
Detector Evaluation Framework
================================

Evaluates the detector's performance over simulated attack/honest streams.
Computes Precision, Recall, and False Positive Rate (FPR).

Targets (from REQUIREMENTS.md REQ-010):
    - Recall > 80% of attack windows detected
    - FPR < 5% on honest-only streams
"""

from __future__ import annotations
import numpy as np
from dataclasses import dataclass, field
from typing import Optional

from src.detector.engine import (
    Detector, DetectionResult,
    generate_honest_stream, generate_attack_stream,
)


@dataclass
class EvaluationResult:
    """Evaluation metrics for the detector."""
    true_positives: int = 0
    false_positives: int = 0
    true_negatives: int = 0
    false_negatives: int = 0
    total_attack_windows: int = 0
    detected_attack_windows: int = 0
    total_honest_blocks: int = 0
    false_alert_blocks: int = 0

    @property
    def precision(self) -> float:
        denom = self.true_positives + self.false_positives
        return self.true_positives / denom if denom > 0 else 0.0

    @property
    def recall(self) -> float:
        denom = self.true_positives + self.false_negatives
        return self.true_positives / denom if denom > 0 else 0.0

    @property
    def fpr(self) -> float:
        denom = self.false_positives + self.true_negatives
        return self.false_positives / denom if denom > 0 else 0.0

    @property
    def f1_score(self) -> float:
        p, r = self.precision, self.recall
        return 2 * p * r / (p + r) if (p + r) > 0 else 0.0

    def summary(self) -> str:
        recall_status = "✅" if self.recall > 0.80 else "❌"
        fpr_status = "✅" if self.fpr < 0.05 else "❌"
        return (
            f"═══════════════════════════════════════\n"
            f"  Detector Evaluation Results\n"
            f"═══════════════════════════════════════\n"
            f"  Precision:  {self.precision:.4f}\n"
            f"  Recall:     {self.recall:.4f} {recall_status} (target >0.80)\n"
            f"  FPR:        {self.fpr:.4f} {fpr_status} (target <0.05)\n"
            f"  F1 Score:   {self.f1_score:.4f}\n"
            f"  ─────────────────────────────────────\n"
            f"  TP: {self.true_positives}  FP: {self.false_positives}\n"
            f"  TN: {self.true_negatives}  FN: {self.false_negatives}\n"
            f"═══════════════════════════════════════"
        )


class DetectorEvaluator:
    """Evaluates detector over multiple attack/honest scenarios.

    Args:
        detector: The Detector instance to evaluate.
        num_scenarios: Number of test scenarios to run.
        blocks_per_scenario: Blocks per scenario.
        seed: Base random seed.
    """

    def __init__(
        self,
        detector: Optional[Detector] = None,
        num_scenarios: int = 100,
        blocks_per_scenario: int = 10000,
        seed: Optional[int] = None,
    ):
        self.detector = detector or Detector()
        self.num_scenarios = num_scenarios
        self.blocks_per_scenario = blocks_per_scenario
        self.seed = seed

    def evaluate(self, progress_callback=None) -> EvaluationResult:
        """Run full evaluation.

        Generates half attack scenarios and half honest scenarios,
        runs the detector on each, and computes aggregate metrics.
        """
        result = EvaluationResult()
        rng = np.random.default_rng(self.seed)

        n_attack = self.num_scenarios // 2
        n_honest = self.num_scenarios - n_attack
        total = self.num_scenarios
        count = 0

        # Attack scenarios
        for i in range(n_attack):
            seed_i = int(rng.integers(0, 2**31))
            attack_start = rng.integers(2000, 4000)
            attack_end = attack_start + rng.integers(2000, 5000)
            attack_end = min(attack_end, self.blocks_per_scenario - 500)

            stream, windows = generate_attack_stream(
                num_blocks=self.blocks_per_scenario,
                attack_start=int(attack_start),
                attack_end=int(attack_end),
                seed=seed_i,
            )

            det_result = self.detector.analyze_stream(stream)
            result.total_attack_windows += len(windows)

            # Check if detector alerts overlap with attack windows
            for (ws, we) in windows:
                detected = False
                for alert in det_result.alerts:
                    if ws <= alert.block_height <= we:
                        detected = True
                        break
                if detected:
                    result.true_positives += 1
                    result.detected_attack_windows += 1
                else:
                    result.false_negatives += 1

            # Check for false positives (alerts outside attack windows)
            for alert in det_result.alerts:
                in_attack = False
                for (ws, we) in windows:
                    if ws <= alert.block_height <= we:
                        in_attack = True
                        break
                if not in_attack:
                    result.false_positives += 1

            count += 1
            if progress_callback:
                progress_callback(count, total)

        # Honest scenarios
        for i in range(n_honest):
            seed_i = int(rng.integers(0, 2**31))
            stream = generate_honest_stream(
                num_blocks=self.blocks_per_scenario,
                seed=seed_i,
            )

            det_result = self.detector.analyze_stream(stream)
            result.total_honest_blocks += self.blocks_per_scenario

            if det_result.num_alerts == 0:
                result.true_negatives += 1
            else:
                result.false_positives += len(det_result.alerts)
                result.false_alert_blocks += det_result.num_alerts

            count += 1
            if progress_callback:
                progress_callback(count, total)

        return result
