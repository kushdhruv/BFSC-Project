# ROADMAP: Advanced Selfish Mining Simulator & Detector

## Milestone: v1.0 — Core PoC

### Phase 1: Baseline Simulator & MDP Modeling (Weeks 1–2)
- **Goal:** Build the foundational MDP state machine and Monte Carlo engine; reproduce known SM1 results.
- **Requirements:** REQ-001, REQ-002, REQ-003, REQ-004, REQ-008, REQ-012, REQ-013
- **Technical Specification:**
  - Create `Environment` and `State(la, lh, fork)` classes with logic to validate valid state transitions.
  - Model the environment purely as a Poisson process using `numpy.random.exponential(scale=1/λ)`.
  - Implement SM1 and Optimal policy as pluggable strategy classes.
- **Statistical Execution:**
  - Run multiple Monte Carlo simulations (50 iterations of 100,000 blocks).
  - Report the baseline profit threshold formally as `mean ± std deviation (σ)`.
  - Establish the 95% Confidence Interval: `CI = mean ± 1.96 × (σ / √n)`.
- **Success criteria:**
  - `Environment` and `State(la, lh, fork)` classes pass unit tests for all valid state transitions.
  - SM1 revenue for `α=0.33, γ=0` matches expected ~0.33 (within CI).
  - Optimal policy revenue for `α=0.25, γ=0.5` exceeds SM1 revenue.
  - Revenue vs α plots match Sapirshtein et al. Figure 1 shape.
- **Status:** 🔲 Not started

### Phase 2: Delay Extension & Empirical Quantification (Weeks 3–4) — 🌟 Research Core
- **Goal:** Extend simulator to event-driven model with network delay; validate H1 and H2.
- **Requirements:** REQ-005, REQ-006, REQ-007, REQ-008, REQ-017
- **Depends on:** Phase 1
- **Technical Specification:**
  - Refactor the `Environment` into an event-driven system using `simpy`.
  - Introduce `delay (da,h)`. When the attacker releases a block, schedule its arrival at honest nodes at `t + da,h`.
- **Data Generation & Validation:**
  - Parameter sweep: `α` ∈ [0.01, 0.40], `delay` ∈ [0ms, 2000ms].
  - Validate **H1** and **H2** using the generated datasets, plotting the boundary where `REV > α`.
- **Success criteria:**
  - `simpy`-based event-driven simulator runs parameter sweeps over `(α, delay)` grid.
  - H1 validated: monotonic revenue increase with delay for fixed α values.
  - H2 validated: specific delay threshold identified for `α < 0.1` profitability.
  - 3D surface plot and 2D heatmap generated with profitability boundary.
  - Comparative plots: Honest vs SM1 vs Delay-Augmented.
  - All results include `mean ± σ` and 95% CI.
- **Status:** 🔲 Not started

### Phase 3: Heuristic Detection Engine (Weeks 5–6) — 🛡️ Practical Core
- **Goal:** Build a statistical anomaly detector for selfish mining from block metadata.
- **Requirements:** REQ-009, REQ-010, REQ-012
- **Depends on:** Phase 1 (needs block stream output format)
- **Technical Specification:**
  - Build a standalone `Detector` class that ingests simulated block streams.
  - Maintain a rolling window (last 1000 blocks) using `pandas`. Flag if the current orphan rate exceeds `μ + 3σ` (Z-score > 3).
  - Track burst releases: `Δt < Network Ping Time` from same miner.
- **Rigorous Evaluation Metrics:**
  - Evaluate detector effectiveness over 10,000 simulated attack/honest hours.
  - Calculate and report: **Precision**, **Recall**, and **False Positive Rate (FPR)**.
- **Success criteria:**
  - `Detector` class accepts block stream and flags selfish mining with combined Z-score + burst logic.
  - Precision, Recall, and FPR calculated over 10,000 simulated hours.
  - Detector correctly identifies >80% of attack windows (Recall target).
  - False positive rate < 5% on honest-only streams.
- **Status:** 🔲 Not started

### Phase 4: Synthesis, Validation & Presentation (Week 7)
- **Goal:** Assemble all modules into a unified Jupyter notebook with narrative flow.
- **Requirements:** REQ-011
- **Depends on:** Phase 1, Phase 2, Phase 3
- **Technical Specification:**
  - Integrate all modules into a master Jupyter Notebook (`Selfish_Mining_PoC.ipynb`).
  - Provide a narrative execution flow: 1. Baseline → 2. Delay Impact Heatmaps → 3. Real-time Detector streaming.
  - Include explicit Limitations and Future Work sections.
- **Success criteria:**
  - `Selfish_Mining_PoC.ipynb` runs end-to-end without errors.
  - Three sections: Baseline → Delay Impact → Detector Demo.
  - All plots inline with markdown explanations.
  - Limitations and future work sections included.
- **Status:** 🔲 Not started
