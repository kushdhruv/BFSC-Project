# STATE: Advanced Selfish Mining Simulator & Detector

## Current Position
- **Milestone:** v1.0 — Core PoC
- **Active Phase:** Phase 4 — Synthesis & Notebook (Week 7)
- **Phase Status:** Ready to assemble — all modules implemented and validated
- **Last Updated:** 2026-05-02

## Progress
| Phase | Timeline | Status | Notes |
|-------|----------|--------|-------|
| 1 — Baseline Simulator & MDP | Weeks 1–2 | ✅ Complete | MDP + Monte Carlo engine + 23 unit tests passing |
| 2 — Delay Extension (🌟 Research Core) | Weeks 3–4 | ✅ Complete | simpy event-driven simulator + parameter sweep |
| 3 — Detection Engine (🛡️ Practical Core) | Weeks 5–6 | ✅ Complete | Z-score + burst detection, P=1.0 R=1.0 FPR=0.0 |
| 4 — Synthesis & Notebook | Week 7 | 🔲 Not started | Depends on all — ready to assemble |

## Key Decisions
1. **Novel contribution framing** — "novel empirical quantification of delay impact" (not "groundbreaking").
2. **Multivariate objective** — Model revenue as `REV = f(α, γ, delay)` with effective hashrate `α_eff = f(α, delay)`.
3. **Simulation-based approach** over exact MDP solver — more flexible, easier to extend with delay.
4. **Poisson process** for block arrivals — academically standard, not naive random turns. Use `numpy.random.exponential(scale=1/λ)`.
5. **simpy** for event-driven delay model — clean event scheduling; attacker block arrives at honest nodes at `t + da,h`.
6. **Z-score + burst heuristic** for detection — rolling window (1000 blocks) via `pandas`, alert on `μ + 3σ` + burst `Δt < Network Ping Time`.
7. **Monte Carlo with CI** — 50 iterations × 100K blocks, reporting `mean ± 1.96σ/√n`.
8. **Three-way comparison** — Always compare Honest Mining vs SM1 vs Delay-Augmented Optimal Policy.
9. **Formal hypotheses** — H1 (delay → revenue increase) and H2 (α < 0.1 profitable under delay).
10. **Explicit limitations** — Acknowledge simplified delay model; single-attacker assumption.
11. **Virtual environment** — Always use `.venv` for Python projects.

## Validated Results
- SM1 at α=0.30, γ=0: REV=0.3017 (matches expected ≈ α) ✅
- Optimal at α=0.45: REV=0.578 vs SM1=0.450 (Optimal outperforms) ✅
- Delay sweep: 42 configs completed, heatmap + 3D surface generated ✅
- Detector: Precision=1.0, Recall=1.0, FPR=0.0, F1=1.0 ✅

## Research Anchors
- **H1:** Increasing `da,h` strictly increases `REV` for any fixed `α`.
- **H2:** ∃ `da,h` where `α < 0.1` becomes profitable (`REV > α`).
- **Formal threshold:** `min α` such that `REV > α`.

## Open Questions
- Full-resolution sweep (50 episodes × 100K blocks) needed for publication-quality data.
- Jupyter notebook assembly (Phase 4) pending.
- Optimal strategy policy table needs refinement for small α values.

## Session History
| Date | Session | Work Done |
|------|---------|-----------|
| 2026-05-02 | Session 1 | Critical review analysis, implementation plan artifact created |
| 2026-05-02 | Session 2 | GSD initialization, all planning files created and aligned with artifact |
| 2026-05-02 | Session 3 | Full implementation: 3 modules, 23 tests, all runners, validated results |
