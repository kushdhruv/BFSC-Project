# REQUIREMENTS: Advanced Selfish Mining Simulator & Detector

## Scope: v1.0 Milestone

### Must Have (v1)

#### REQ-001: MDP State Machine
- Implement state `(la, lh, fork)` with fork ∈ {irrelevant, relevant, active}.
- Action space: Wait, Adopt, Override, Match.
- State transitions must match Sapirshtein et al. Table 1.
- Create `Environment` class managing state transitions and `State` dataclass.
- Priority: **must**

#### REQ-002: Monte Carlo Simulation Engine
- Run configurable number of iterations (default: 50 × 100,000 blocks).
- Accept parameters: `α` ∈ [0.0, 0.5], `γ` ∈ [0.0, 1.0].
- Output: attacker relative revenue `REV`.
- Priority: **must**

#### REQ-003: Baseline Validation
- Reproduce SM1 profit threshold (~33% for γ=0, ~25% for γ=0.5).
- Reproduce optimal policy threshold (~23.2% for γ=0.5).
- Match paper's Figure 1 revenue curves within ±1% error.
- Priority: **must**

#### REQ-004: Poisson Block Arrival Model
- Block inter-arrival times drawn from `Exp(λ)` where `λ` scales dynamically with total network hash power.
- Use `numpy.random.exponential(scale=1/λ)` for timing.
- Attacker finds block with probability `α`; honest with probability `1 - α`.
- Priority: **must**

#### REQ-005: Delay-Augmented Simulator
- Event-driven simulation using `simpy`.
- Refactor `Environment` into event-driven system.
- Introduce `da,h` (ms) — when attacker releases a block, schedule its arrival at honest nodes at `t + da,h`.
- Parameter sweep: `α` ∈ [0.01, 0.40], `delay` ∈ [0, 2000ms].
- Priority: **must**

#### REQ-006: Hypothesis Validation
- **H1:** Plot `REV` vs `delay` for fixed `α` values → show monotonic increase.
- **H2:** Identify minimum `delay` where `α = 0.05` and `α = 0.10` become profitable (`REV > α`).
- Plot the profitability boundary where `REV > α`.
- Priority: **must**

#### REQ-007: Visualization Suite
- 3D surface plot: `REV` as function of `(α, delay)`.
- 2D heatmap: profitability boundary where `REV > α`.
- Comparative line plots: Honest vs SM1 vs Delay-Augmented.
- Priority: **must**

#### REQ-008: Statistical Reporting
- All results reported as `mean ± σ`.
- 95% Confidence Interval: `CI = mean ± 1.96 × (σ / √n)`.
- Report across multiple Monte Carlo iterations (default n=50).
- Priority: **must**

#### REQ-009: Detection Engine
- Standalone `Detector` class ingesting block stream (list of block metadata dicts).
- Rolling window (configurable, default: 1000 blocks) for orphan rate tracking using `pandas`.
- Z-score anomaly detection: alert if orphan rate > `μ + 3σ` (Z-score > 3).
- Burst detection: flag if ≥3 blocks from same miner within `Δt < T` seconds (burst tracking with `Δt < Network Ping Time`).
- Combined logic: `if z_score_alert AND burst_alert → SELFISH_MINING_DETECTED`.
- Priority: **must**

#### REQ-010: Detector Evaluation
- Run detector over 10,000 simulated hours (mixed attack/honest).
- Calculate: **Precision**, **Recall**, **False Positive Rate (FPR)**.
- Recall target: >80% of attack windows detected.
- FPR target: <5% on honest-only streams.
- Priority: **must**

#### REQ-011: Integrated Jupyter Notebook
- Master notebook `Selfish_Mining_PoC.ipynb` with narrative flow.
- Sections: 1. Baseline → 2. Delay Impact Heatmaps → 3. Real-time Detector streaming.
- All plots inline with markdown explanations.
- Include explicit Limitations and Future Work sections.
- Priority: **must**

### Should Have (v1)

#### REQ-012: Configurable Policies
- Support pluggable mining strategies (SM1, Optimal, Honest) as strategy classes.
- Easy to add new strategies without modifying simulation core.
- Priority: **should**

#### REQ-013: Reproducible Seeds
- All random processes accept a `seed` parameter for reproducibility.
- Default experiments use documented seed values.
- Priority: **should**

### Research Requirements

#### REQ-017: Comparative Baseline Analysis
- Strictly compare outcomes across three paradigms: **Honest Mining vs SM1 vs Delay-Augmented Optimal Policy**.
- Generate side-by-side revenue comparison plots for identical `(α, γ)` configurations.
- Quantify the revenue delta between SM1 and delay-augmented model.
- Priority: **must**

#### REQ-018: Effective Hashrate Quantification
- Compute and report `α_eff = f(α, delay)` — the effective hashrate an attacker achieves under delay.
- Show how `α_eff` diverges from raw `α` as delay increases.
- Priority: **must**

### Nice to Have (v2 / Future)

#### REQ-014: Multi-Attacker Simulation
- Extend MDP to 2-3 independent attackers with separate `α` values.
- Priority: **nice**

#### REQ-015: Real Network Topology
- Graph-based delay model with asymmetric, path-dependent latency.
- Map nodes to geographical AWS/GCP regions.
- Priority: **nice**

#### REQ-016: PoS Analogue
- Model Ethereum validator withholding under LMD-GHOST.
- Priority: **nice**

### Out of Scope (v1)
- Real Bitcoin node integration (RPC/P2P).
- Live network monitoring dashboard.
- GPU-accelerated simulation.
- Full mdptoolbox-based exact MDP solver (we use simulation-based approach).
