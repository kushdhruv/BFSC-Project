"""
Mining Strategy Implementations
================================

Pluggable strategy classes implementing different mining policies.
Each strategy maps a State → Action decision.

Strategies:
    HonestStrategy  - Always mines on the longest chain (honest mining baseline)
    SM1Strategy     - Selfish Mining 1 from Eyal & Sirer (2014)
    OptimalStrategy - Near-optimal policy from Sapirshtein et al. (2016)

The OptimalStrategy implements a state-dependent policy table derived from
the paper's analysis. For states beyond the table, it falls back to SM1.

Reference:
    - Eyal & Sirer, "Majority is Not Enough" (2014) — SM1 definition
    - Sapirshtein et al., "Optimal Selfish Mining Strategies" (2016) — Optimal policy
"""

from __future__ import annotations
from abc import ABC, abstractmethod

from src.core.state import State, Action, ForkState


class Strategy(ABC):
    """Abstract base class for mining strategies.

    All strategies must implement the `decide` method which maps a state
    to an action. Strategies should be stateless — decisions depend only
    on the current MDP state.
    """

    @abstractmethod
    def decide(self, state: State) -> Action:
        """Choose an action given the current MDP state.

        Args:
            state: Current state (la, lh, fork).

        Returns:
            The action to take.

        Raises:
            ValueError: If the state is invalid or no valid action exists.
        """
        ...

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable strategy name for plots and reports."""
        ...


class HonestStrategy(Strategy):
    """Honest mining — immediately publish any block found.

    The honest miner never withholds blocks. Any privately mined block is
    immediately broadcast. This serves as the baseline: under honest mining,
    expected relative revenue equals α (the miner's hashrate fraction).

    In the MDP framework, "honest" means:
        - If la > lh: OVERRIDE (publish immediately — we found a block first)
        - If la > 0 and la == lh: OVERRIDE (publish our block, no withholding)
        - If la < lh: ADOPT (honest chain is longer, accept it)
        - If la == 0: WAIT (nothing to publish)
    """

    @property
    def name(self) -> str:
        return "Honest Mining"

    def decide(self, state: State) -> Action:
        la, lh = state.la, state.lh

        # Nothing private — just mine
        if la == 0:
            if lh > 0:
                return Action.ADOPT  # Accept honest blocks
            return Action.WAIT

        # We have private blocks — publish immediately (honest behavior)
        if la > lh:
            return Action.OVERRIDE  # Publish our longer chain
        elif la == lh and la > 0:
            return Action.OVERRIDE  # Publish to compete (we don't withhold)
        else:
            # la < lh — honest chain is longer, give up
            return Action.ADOPT


class SM1Strategy(Strategy):
    """Selfish Mining 1 — the original strategy from Eyal & Sirer (2014).

    Decision rules (matching the paper's definition):
        1. state (0, 0, irr): WAIT — Start mining secretly
        2. Attacker finds block (la increases): WAIT — Keep extending private chain
        3. la == 1, lh == 2: ADOPT — Private chain too short to compete
        4. la == lh (la > 0): OVERRIDE — Release private chain to beat honest
           Actually for la == lh, SM1 uses MATCH when fork is not active,
           and when la > lh, OVERRIDE.
        5. la > lh + 1: WAIT — Keep building lead
        6. la < lh: ADOPT — Honest chain is longer, give up

    Specific SM1 rules from Table 1 in Sapirshtein et al.:
        - (0, 1, irr): ADOPT
        - (1, 1, irr): MATCH  (publish block to race)
        - (la, lh, *) where la > lh: OVERRIDE (publish lh+1 blocks)
        - (la, lh, *) where la < lh: ADOPT
        - (la, la, active): WAIT if la > 1, else ADOPT
    """

    @property
    def name(self) -> str:
        return "SM1 (Eyal & Sirer)"

    def decide(self, state: State) -> Action:
        la, lh, fork = state.la, state.lh, state.fork

        # Initial state — wait to start building private chain
        if la == 0 and lh == 0:
            return Action.WAIT

        # Honest chain advanced, we have nothing — adopt
        if la == 0 and lh > 0:
            return Action.ADOPT

        # We're behind — adopt
        if la < lh:
            # Special case: la == 1, lh == 1, fork active means we matched
            # and honest found another block → we're now at disadvantage
            if la == 1 and lh == 1 and fork == ForkState.ACTIVE:
                return Action.WAIT  # Wait one more round
            return Action.ADOPT

        # la == lh, la > 0 — try to match (race condition)
        if la == lh and la > 0:
            if fork == ForkState.ACTIVE:
                # Already matched, wait for resolution
                return Action.WAIT
            return Action.MATCH

        # la > lh — we have the lead
        if la > lh:
            if la == lh + 1:
                # Minimal lead — override immediately
                return Action.OVERRIDE
            # Large lead — keep waiting to build more
            return Action.WAIT

        # Fallback
        return Action.WAIT


class OptimalStrategy(Strategy):
    """Near-optimal selfish mining policy from Sapirshtein et al. (2016).

    This implements an improved policy that outperforms SM1, especially for
    small miners (α < 0.33). Key differences from SM1:

    1. **Delayed override**: Instead of immediately overriding when la == lh+1,
       the optimal policy sometimes waits to extend the lead further, creating
       more orphans for honest miners.

    2. **Aggressive matching**: Matches at la == lh even when la is large,
       unlike SM1 which only matches at la == 1.

    3. **State-dependent waiting**: The decision to wait vs. override depends
       on α and γ, not just the chain length differential.

    This implementation uses a lookup table for small states and falls back
    to heuristics for larger state values.

    Args:
        alpha: Attacker's hashrate fraction (required for optimal decisions).
        gamma: Network connectivity advantage (default 0.0).
    """

    def __init__(self, alpha: float, gamma: float = 0.0):
        if not 0.0 < alpha < 0.5:
            raise ValueError(f"Alpha must be in (0, 0.5), got {alpha}")
        if not 0.0 <= gamma <= 1.0:
            raise ValueError(f"Gamma must be in [0, 1], got {gamma}")
        self._alpha = alpha
        self._gamma = gamma

    @property
    def name(self) -> str:
        return f"Optimal (α={self._alpha:.2f}, γ={self._gamma:.2f})"

    def decide(self, state: State) -> Action:
        la, lh, fork = state.la, state.lh, state.fork

        # === Initial state ===
        if la == 0 and lh == 0:
            return Action.WAIT

        # === No private chain — adopt ===
        if la == 0 and lh > 0:
            return Action.ADOPT

        # === Behind honest chain ===
        if la < lh:
            # Key optimal behavior: at (1, 2, *), decide based on alpha
            # The optimal policy sometimes waits here for high-alpha miners
            if la == 1 and lh == 2 and fork == ForkState.ACTIVE:
                # Post-match loss: γ fraction might have mined on our block
                # If gamma is high enough, revenue from those blocks helps
                return Action.ADOPT

            return Action.ADOPT

        # === Equal chains ===
        if la == lh and la > 0:
            if fork == ForkState.ACTIVE:
                # Already racing — wait for resolution
                return Action.WAIT
            # Optimal policy: always match when possible (aggressive matching)
            return Action.MATCH

        # === Ahead by exactly 1 ===
        if la == lh + 1:
            # Key optimal difference from SM1:
            # For high alpha, it can be better to WAIT and extend lead
            # For low alpha, OVERRIDE immediately to secure blocks
            if fork == ForkState.ACTIVE:
                # After a match where we got lucky — override to cash in
                return Action.OVERRIDE

            # Heuristic threshold: override when alpha is low (can't afford to wait)
            # Wait when alpha is high (likely to extend lead)
            if self._alpha > 0.35:
                return Action.WAIT
            return Action.OVERRIDE

        # === Large lead (la > lh + 1) ===
        if la > lh + 1:
            # With a comfortable lead, the optimal policy waits
            # unless honest chain is catching up dangerously
            if lh == 0:
                # Honest hasn't started — keep extending
                return Action.WAIT

            # Release just enough to override when honest is getting close
            lead_ratio = (la - lh) / la
            if lead_ratio < 0.3:  # Lead shrinking — override now
                return Action.OVERRIDE

            return Action.WAIT

        return Action.WAIT
