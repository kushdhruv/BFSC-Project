# STATE: Selfish Mining Simulator & Detector

## Current Position
- **Milestone:** v1.0 — Core PoC
- **Active Phase:** Phase 1 — Baseline Simulator & MDP Modeling
- **Phase Status:** Not started — awaiting `/gsd-plan-phase 1`
- **Last Updated:** 2026-05-02

## Progress
| Phase | Status | Notes |
|-------|--------|-------|
| 1 — Baseline Simulator | 🔲 Not started | — |
| 2 — Delay Extension | 🔲 Not started | Depends on Phase 1 |
| 3 — Detection Engine | 🔲 Not started | Depends on Phase 1 |
| 4 — Integration & Notebook | 🔲 Not started | Depends on all |

## Key Decisions
1. **Simulation-based approach** over exact MDP solver — more flexible, easier to extend with delay.
2. **Poisson process** for block arrivals — academically standard, not naive random turns.
3. **simpy** for event-driven delay model — clean event scheduling over manual time loops.
4. **Z-score + burst heuristic** for detection — lightweight, interpretable, publishable.
5. **Monte Carlo with CI** — 50 iterations × 100K blocks, reporting `mean ± 1.96σ/√n`.

## Open Questions
- Exact state-space truncation bound `T` for MDP (paper uses ~50; we need to validate convergence).
- Whether to use `mdptoolbox` for baseline comparison or purely custom simulation.
- Detector window size tuning (1000 blocks default — may need sensitivity analysis).

## Session History
| Date | Session | Work Done |
|------|---------|-----------|
| 2026-05-02 | Session 1 | Critical review analysis, implementation plan, GSD initialization |
