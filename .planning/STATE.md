# STATE: Advanced Selfish Mining Simulator & Detector

## Current Position
- **Milestone:** v1.0 — Core PoC
- **Active Phase:** Phase 1 — Baseline Simulator & MDP Modeling (Weeks 1–2)
- **Phase Status:** Not started — awaiting `/gsd-plan-phase 1`
- **Last Updated:** 2026-05-02

## Progress
| Phase | Timeline | Status | Notes |
|-------|----------|--------|-------|
| 1 — Baseline Simulator & MDP | Weeks 1–2 | 🔲 Not started | Foundation: MDP + Monte Carlo |
| 2 — Delay Extension (🌟 Research Core) | Weeks 3–4 | 🔲 Not started | Depends on Phase 1 |
| 3 — Detection Engine (🛡️ Practical Core) | Weeks 5–6 | 🔲 Not started | Depends on Phase 1 |
| 4 — Synthesis & Notebook | Week 7 | 🔲 Not started | Depends on all |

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

## Research Anchors
- **H1:** Increasing `da,h` strictly increases `REV` for any fixed `α`.
- **H2:** ∃ `da,h` where `α < 0.1` becomes profitable (`REV > α`).
- **Formal threshold:** `min α` such that `REV > α`.

## Open Questions
- Exact state-space truncation bound `T` for MDP (paper uses ~50; we need to validate convergence).
- Whether to use `mdptoolbox` for baseline comparison or purely custom simulation.
- Detector window size tuning (1000 blocks default — may need sensitivity analysis).
- Optimal grid resolution for parameter sweep (α step size, delay step size).

## Session History
| Date | Session | Work Done |
|------|---------|-----------|
| 2026-05-02 | Session 1 | Critical review analysis, implementation plan artifact created |
| 2026-05-02 | Session 2 | GSD initialization, all planning files created and aligned with artifact |
