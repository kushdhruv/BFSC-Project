# ROADMAP: Selfish Mining Simulator & Detector

## Milestone: v1.0 — Core PoC

### Phase 1: Baseline Simulator & MDP Modeling
- **Goal:** Build the foundational MDP state machine and Monte Carlo engine; reproduce known SM1 results.
- **Requirements:** REQ-001, REQ-002, REQ-003, REQ-004, REQ-013
- **Success criteria:**
  - `Environment` and `State(la, lh, fork)` classes pass unit tests for all valid state transitions.
  - SM1 revenue for `α=0.33, γ=0` matches expected ~0.33 (within CI).
  - Optimal policy revenue for `α=0.25, γ=0.5` exceeds SM1 revenue.
  - Revenue vs α plots match Sapirshtein et al. Figure 1 shape.
- **Status:** 🔲 Not started

### Phase 2: Delay Extension & Empirical Quantification
- **Goal:** Extend simulator to event-driven model with network delay; validate H1 and H2.
- **Requirements:** REQ-005, REQ-006, REQ-007, REQ-008
- **Depends on:** Phase 1
- **Success criteria:**
  - `simpy`-based event-driven simulator runs parameter sweeps over `(α, delay)` grid.
  - H1 validated: monotonic revenue increase with delay for fixed α values.
  - H2 validated: specific delay threshold identified for `α < 0.1` profitability.
  - 3D surface plot and 2D heatmap generated with profitability boundary.
  - Comparative plots: Honest vs SM1 vs Delay-Augmented.
  - All results include `mean ± σ` and 95% CI.
- **Status:** 🔲 Not started

### Phase 3: Heuristic Detection Engine
- **Goal:** Build a statistical anomaly detector for selfish mining from block metadata.
- **Requirements:** REQ-009, REQ-010, REQ-012
- **Depends on:** Phase 1 (needs block stream output format)
- **Success criteria:**
  - `Detector` class accepts block stream and flags selfish mining with combined Z-score + burst logic.
  - Precision, Recall, and FPR calculated over 10,000 simulated hours.
  - Detector correctly identifies >80% of attack windows (Recall target).
  - False positive rate < 5% on honest-only streams.
- **Status:** 🔲 Not started

### Phase 4: Integration, Notebook & Presentation
- **Goal:** Assemble all modules into a unified Jupyter notebook with narrative flow.
- **Requirements:** REQ-011
- **Depends on:** Phase 1, Phase 2, Phase 3
- **Success criteria:**
  - `Selfish_Mining_PoC.ipynb` runs end-to-end without errors.
  - Three sections: Baseline → Delay Impact → Detector Demo.
  - All plots inline with markdown explanations.
  - Limitations and future work sections included.
- **Status:** 🔲 Not started
