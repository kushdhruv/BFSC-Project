"""
Module 1: Baseline Selfish Mining Simulator & MDP Modeling
==========================================================

Implements the Markov Decision Process (MDP) state machine from
Sapirshtein et al. (2016) with Monte Carlo simulation engine.

Classes:
    ForkState  - Enum for fork status (irrelevant, relevant, active)
    State      - MDP state (la, lh, fork) dataclass
    Action     - Enum for attacker actions (wait, adopt, override, match)
    Strategy   - ABC for mining strategies
    SM1Strategy - Selfish Mining 1 (Eyal & Sirer 2014)
    OptimalStrategy - Optimal policy from Sapirshtein et al.
    HonestStrategy - Honest mining baseline
    Environment - MDP state machine managing transitions
    MonteCarloEngine - Statistical simulation engine with CI reporting
"""

from src.core.state import ForkState, State, Action
from src.core.strategies import Strategy, SM1Strategy, OptimalStrategy, HonestStrategy
from src.core.environment import Environment
from src.core.monte_carlo import MonteCarloEngine, SimulationResult

__all__ = [
    "ForkState", "State", "Action",
    "Strategy", "SM1Strategy", "OptimalStrategy", "HonestStrategy",
    "Environment",
    "MonteCarloEngine", "SimulationResult",
]
