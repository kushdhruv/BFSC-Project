# PROJECT: Advanced Selfish Mining Simulator & Detector

## Executive Summary
Our goal is to build upon the foundation established by Sapirshtein et al. while providing a **novel empirical quantification of delay impact**. While the original paper mathematically proves that selfish mining is optimal and that network delay breaks the Bitcoin security assumption, it leaves a significant gap: it does not quantify the exact relationship between network delay and attacker revenue, nor does it provide a practical detection mechanism.

This project bridges that gap by modeling the objective as a multivariate function `REV = f(α, γ, delay)` and introducing the concept of **effective hashrate** `α_eff = f(α, delay)`. By combining robust stochastic modeling with a practical detection engine, this project delivers a comprehensive Proof of Concept (PoC) that is both academically rigorous and industrially actionable.

## Problem Statement
The foundational paper by Sapirshtein, Sompolinsky & Zohar (2016) mathematically proves that selfish mining is optimal and that network delay breaks the Bitcoin security assumption (`α > 0` suffices under delay). However, it leaves three critical gaps:

1. **No empirical quantification** — Proposition 3 proves delay helps attackers but never measures *how much*.
2. **No detection mechanism** — The paper identifies the threat but proposes no way to detect it in the wild.
3. **Simplistic delay model** — Delay is treated as a static, asymmetric scalar rather than variable path-dependent latency.

## Research Hypotheses
- **H1:** Increasing network delay `da,h` strictly increases the attacker's relative revenue `REV` for any given base hashrate `α`.
- **H2:** There exists a quantifiable delay threshold `da,h` where an attacker with a heavily constrained hashrate (`α < 0.1`) becomes profitable (`REV > α`).

## Core Modeling Paradigm
- **Objective function:** `REV = f(α, γ, delay)`
- **Effective hashrate:** `α_eff = f(α, delay)` — a novel concept quantifying how delay amplifies an attacker's effective mining power.
- **Stochastic process:** Block arrivals modeled as a strict **Poisson process**; inter-arrival times follow **Exponential distribution** `Exp(λ)`, where `λ` scales dynamically with total network hash power.
- **Formal threshold:** The profit threshold is formally defined as the minimum hashrate: `min α` such that `REV > α`.

## Architecture (3 Modules)

### 🧪 Module 1: Baseline Selfish Mining Simulator (The Foundation)
**Goal:** A state-machine simulator modeling the attacker's MDP (Markov Decision Process).
- **State Space:** `(la, lh, fork)` where `la` = attacker chain length, `lh` = honest chain length, `fork` ∈ {irrelevant, relevant, active}.
- **Action Space:** Wait, Adopt, Override, Match.
- **Inputs:** `α` (attacker power), `γ` (network advantage).
- **Outputs:** Expected relative revenue for the attacker (`REV`).
- **Technical:** Create `Environment` and `State(la, lh, fork)` classes with logic to validate valid state transitions. Model the environment purely as a Poisson process using `numpy.random.exponential(scale=1/λ)`.

### 📊 Module 2: Delay Impact Simulation (Novel Empirical Quantification)
**Goal:** Extend Module 1 to introduce network latency (`delay`) to quantify `α_eff = f(α, delay)`.
- **Mechanism:** Transition from a round-based model to an event-driven time model using `simpy`. The honest network is artificially fragmented, where `da,h` (delay from attacker to honest) gives the attacker a propagation head start.
- **Technical:** When the attacker releases a block, schedule its arrival at honest nodes at `t + da,h`. Parameter sweep: `α` ∈ [0.01, 0.40], `delay` ∈ [0ms, 2000ms].
- **Outputs:** 3D surface plots and 2D heatmaps proving exactly how delay influences `REV`.
- **Comparative Baseline:** Strictly compare outcomes across three paradigms: **Honest Mining vs. SM1 vs. Delay-Augmented Optimal Policy.**

### 🛡️ Module 3: Selfish Mining Detector (The Practical Defense)
**Goal:** Build a heuristic-based detection engine that analyzes block metadata to flag ongoing attacks.
- **Signals Tracked:**
  1. **Fork Rate (Orphans):** Statistical anomaly detection on the rolling average of orphaned blocks using `pandas` rolling window (last 1000 blocks). Flag if orphan rate exceeds `μ + 3σ` (Z-score > 3).
  2. **Burst Releases:** Multiple blocks broadcast by the same entity with timestamps `< T` (burst tracking with `Δt < Network Ping Time`).
- **Logic:** `if (z_score(fork_rate) > threshold AND burst_blocks detected) → Alert: Selfish Mining`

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
- Simplified delay model (uniform/static, not path-dependent network hops).
- Single-attacker assumption (no multi-pool Nash equilibrium).

## Future Work
1. Extending the MDP to handle **multi-attacker** (pool coalition) scenarios.
2. Integrating a **real network topology** graph (e.g., mapping nodes to geographical AWS/GCP regions) to simulate asymmetric propagation delays.
3. PoS analogue (Ethereum validator withholding under LMD-GHOST).

## Source Paper
Sapirshtein, Sompolinsky & Zohar — *Optimal Selfish Mining Strategies in Bitcoin* (Financial Cryptography 2016).

## Course Context
Blockchain Foundations & Smart Contracts — Semester 6 Project.
