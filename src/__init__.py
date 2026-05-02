"""
Advanced Selfish Mining Simulator & Detector
=============================================

A research-grade implementation for empirical quantification of network delay's
impact on selfish mining profitability in Bitcoin, with a heuristic detection engine.

Based on: Sapirshtein, Sompolinsky & Zohar —
"Optimal Selfish Mining Strategies in Bitcoin" (Financial Cryptography 2016)

Modules:
    core     - Baseline MDP simulator with Monte Carlo engine
    delay    - Delay-augmented event-driven simulator (simpy)
    detector - Statistical anomaly detection for selfish mining
    utils    - Shared utilities, plotting, and statistical helpers
"""

__version__ = "1.0.0"
__author__ = "BFSC Research Project"
