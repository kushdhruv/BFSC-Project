"""
Module 3: Heuristic Detection Engine for Selfish Mining
=========================================================

Implements a statistical anomaly detector that analyzes block metadata
streams to identify ongoing selfish mining attacks.

Detection Signals:
    1. Fork Rate (Orphans): Z-score anomaly on rolling orphan rate
       using pandas rolling window (configurable, default: 1000 blocks).
       Alert if orphan rate exceeds μ + 3σ (Z-score > 3).

    2. Burst Releases: Multiple blocks from same miner with timestamps
       Δt < T (where T = network ping time). Indicates private chain release.

Combined Logic:
    if (z_score_alert AND burst_alert) → SELFISH_MINING_DETECTED

Evaluation Metrics:
    - Precision: TP / (TP + FP)
    - Recall: TP / (TP + FN)
    - False Positive Rate (FPR): FP / (FP + TN)
    - Target: Recall > 80%, FPR < 5%

Reference: PROJECT.md Module 3 specification
"""

from src.detector.engine import Detector, DetectionResult, AlertEvent
from src.detector.evaluator import DetectorEvaluator, EvaluationResult

__all__ = [
    "Detector", "DetectionResult", "AlertEvent",
    "DetectorEvaluator", "EvaluationResult",
]
