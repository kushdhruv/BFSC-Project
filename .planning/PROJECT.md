# PROJECT: Selfish Mining Simulator & Detector

## Vision
Build a scientifically rigorous Python-based Proof of Concept (PoC) that provides a **novel empirical quantification** of how network delay impacts selfish mining profitability in Bitcoin, and delivers a practical detection engine to identify ongoing attacks.

## Problem Statement
The foundational paper by Sapirshtein, Sompolinsky & Zohar (2016) mathematically proves that selfish mining is optimal and that network delay breaks the Bitcoin security assumption (`α > 0` suffices under delay). However, it leaves three critical gaps:

1. **No empirical quantification** — Proposition 3 proves delay helps attackers but never measures *how much*.
2. **No detection mechanism** — The paper identifies the threat but proposes no way to detect it in the wild.
3. **Simplistic delay model** — Delay is treated as a static, asymmetric scalar rather than variable path-dependent latency.

## Research Hypotheses
- **H1:** Increasing network delay `da,h` strictly increases the attacker's relative revenue `REV` for any given base hashrate `α`.
- **H2:** There exists a quantifiable delay threshold `da,h` where an attacker with `α < 0.1` becomes profitable (`REV > α`).

## Core Modeling Paradigm
- **Objective function:** `REV = f(α, γ, delay)`
- **Effective hashrate:** `α_eff = f(α, delay)`
- **Stochastic process:** Block arrivals modeled as a **Poisson process**; inter-arrival times follow **Exponential distribution** `Exp(λ)`.
- **Formal threshold:** `min α` such that `REV > α`.

## Architecture (3 Modules)

### Module 1: Baseline Selfish Mining Simulator
- MDP state machine: `State(la, lh, fork)`.
- Action space: Wait, Adopt, Override, Match.
- Inputs: `α`, `γ`. Output: `REV`.

### Module 2: Delay-Augmented Event-Driven Simulator
- Event-driven system using `simpy`.
- Introduces `da,h` — attacker's block arrives at honest nodes at `t + da,h`.
- Outputs: 3D surface plots, 2D heatmaps of `REV` vs `(α, delay)`.
- Comparative baselines: Honest Mining vs SM1 vs Delay-Augmented Optimal Policy.

### Module 3: Heuristic Detection Engine
- Ingests simulated block streams.
- Signals: orphan rate anomaly (Z-score > 3), burst block releases (`Δt < T`).
- Metrics: Precision, Recall, False Positive Rate (FPR).

## Technology Stack
- **Language:** Python 3.10+
- **Math/Stats:** `numpy`, `scipy`
- **Simulation:** `simpy` (event-driven)
- **Data/Analysis:** `pandas`
- **Visualization:** `matplotlib`, `seaborn`
- **Notebook:** Jupyter (final PoC assembly)

## Statistical Rigor
- Monte Carlo: 50 iterations × 100,000 blocks per configuration.
- Report: `mean ± σ` for all metrics.
- 95% Confidence Interval: `CI = mean ± 1.96 × (σ / √n)`.

## Limitations (Acknowledged)
- Simplified delay model (uniform/static, not path-dependent).
- Single-attacker assumption (no multi-pool Nash equilibrium).

## Future Work
1. Multi-attacker (pool coalition) scenarios.
2. Real network topology graphs (AWS/GCP region-mapped nodes).
3. PoS analogue (Ethereum validator withholding).

## Source Paper
Sapirshtein, Sompolinsky & Zohar — *Optimal Selfish Mining Strategies in Bitcoin* (Financial Cryptography 2016).

## Course Context
Blockchain Foundations & Smart Contracts — Semester 6 Project.
