# Advanced Selfish Mining Simulator & Detector (BFSC Project)

A comprehensive, research-grade suite that moves beyond theoretical models to provide a novel empirical quantification of network constraints on selfish mining profitability. This project evaluates traditional Proof-of-Work vulnerabilities, Proof-of-Stake adaptations, and game-theoretic cartel dynamics.

## Features: 8 Interactive Research Modules

This project is built as a unified Streamlit dashboard featuring 8 modular simulations:

1. **Baseline MDP:** Verifies the closed-form Sapirshtein SM1 exact revenue formula against Monte Carlo simulations.
2. **Delay Impact (Novel):** Quantifies how network propagation latency ($d_{a,h}$) artificially boosts attacker hashrate.
3. **Detection Engine:** Implements a Z-score heuristic sliding window to catch block withholding attacks in real-time.
4. **Eclipse Composition:** Simulates an attacker isolating a portion of the honest network to drastically lower the profitability threshold.
5. **Coalition Simulator (MPSMC):** Models multiple sub-threshold pools colluding, factoring in internal sync delay ($d_{int}$) via a coordination bias penalty ($q_c$).
6. **Difficulty Exploitation:** Demonstrates the second-order compounding effects of manipulating the difficulty adjustment algorithm over multiple epochs.
7. **PoS Validator Withholding:** Adapts the block-withholding concept to Ethereum's LMD-GHOST protocol via strategic attestation delays.
8. **Cartel Scaling (Novel):** Analyzes the "Tragedy of the Commons" as more pools join a selfish mining cartel, proving a mathematical upper limit to collusion sizes.

## Repository Structure

```
├── app.py                      # Main Streamlit Dashboard (Entry Point)
├── data/                       # Contains insights.json from mass parameter sweeps
├── src/                        # Core simulation logic
│   ├── core/                   # Baseline MDP and Monte Carlo engines
│   ├── delay/                  # Latency and event-driven timing simulations
│   ├── detector/               # Heuristic detection algorithms
│   └── network/                # Advanced modules (Coalition, Eclipse, PoS, Difficulty)
├── src/research_sweeps.py      # Background script to generate mass parameter sweep data
├── COMPREHENSIVE_RESEARCH_REPORT.md # Full detailed project report
└── selfish_mining_critical_review.md # Initial critical literature review
```

## Quick Start

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
2. **Run the Dashboard:**
   ```bash
   streamlit run app.py
   ```
3. **Generate Research Sweeps (Optional):**
   ```bash
   python src/research_sweeps.py
   ```

## Key Findings & Mass Parameter Sweeps

To back our findings, we simulated over **350,000 parameter combinations** across all modules. Detailed results, including Best Case Scenarios, Worst Case Scenarios, and Optimal Real-World Actions, are natively embedded at the bottom of each tab in the live dashboard under the **🔬 Research Conclusions** sections.
