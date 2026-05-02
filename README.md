# Selfish Mining Simulator & Detector

A novel empirical quantification of network delay's impact on selfish mining profitability in Bitcoin, with a practical detection engine.

## Project Structure

```
.planning/           # GSD project planning artifacts
├── PROJECT.md       # Vision, architecture, hypotheses
├── REQUIREMENTS.md  # Scoped requirements with REQ-IDs
├── ROADMAP.md       # 4-phase roadmap with success criteria
├── STATE.md         # Project memory & session tracking
├── config.json      # Workflow configuration
└── phases/          # Phase-specific plans & summaries
    ├── 01-baseline-simulator/
    ├── 02-delay-extension/
    ├── 03-detection-engine/
    └── 04-integration-notebook/

src/                 # Source code (created during execution)
notebooks/           # Jupyter notebooks
```

## Quick Start

```bash
# Plan the next phase
/gsd-plan-phase 1

# Execute the phase
/gsd-execute-phase 1

# Check progress
/gsd-progress
```

## Based On
Sapirshtein, Sompolinsky & Zohar — *Optimal Selfish Mining Strategies in Bitcoin* (FC 2016)
