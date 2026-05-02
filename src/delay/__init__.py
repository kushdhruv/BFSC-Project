"""
Module 2: Delay-Augmented Event-Driven Simulator
==================================================

Extends the baseline MDP simulator with network propagation delay using
simpy for event-driven simulation. This is the **research core** of the
project — it provides the novel empirical quantification of how network
delay impacts selfish mining profitability.

Key Concepts:
    - da,h (delay_ah): Propagation delay from attacker to honest network.
      When the attacker releases a block, it arrives at honest nodes at t + da,h.
    - α_eff (effective hashrate): The effective mining power an attacker achieves
      under delay conditions. α_eff = f(α, delay) > α when delay > 0.
    - Propagation head start: During the delay window, the honest network
      may continue mining on a stale tip, giving the attacker a temporal advantage.

Event-Driven Model:
    Instead of round-based simulation, we use simpy to model continuous time:
    1. Block arrival events are Poisson (same as baseline)
    2. Publication events are delayed by da,h
    3. Fork resolution considers which blocks were visible when

This module validates:
    - H1: Increasing da,h strictly increases REV for any fixed α
    - H2: ∃ da,h where α < 0.1 becomes profitable (REV > α)

Reference: Sapirshtein et al. Section 6 (Proposition 3)
"""

from src.delay.simulator import DelaySimulator, DelayConfig, DelayResult
from src.delay.sweep import DelaySweepEngine, SweepResult

__all__ = [
    "DelaySimulator", "DelayConfig", "DelayResult",
    "DelaySweepEngine", "SweepResult",
]
