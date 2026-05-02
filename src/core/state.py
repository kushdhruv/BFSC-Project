"""
MDP State Space and Action Definitions
========================================

Implements the state representation (la, lh, fork) and action space
from Sapirshtein et al. (2016), Table 1.

State Space:
    - la: Length of attacker's private chain beyond the fork point
    - lh: Length of honest network's chain beyond the fork point
    - fork ∈ {irrelevant, relevant, active}:
        * irrelevant: No active fork; honest miners build on main chain
        * relevant: A fork exists and some honest miners mine on attacker's block
        * active: Attacker has published a block competing with honest chain

Action Space:
    - WAIT: Continue mining secretly; extend private chain
    - ADOPT: Abandon private chain; resume honest mining on lh chain
    - OVERRIDE: Release lh+1 blocks from private chain to surpass honest chain
    - MATCH: Release blocks equal to honest chain length to cause a race

Reference: Sapirshtein et al., Table 1 — State Transition Rules
"""

from __future__ import annotations
from dataclasses import dataclass
from enum import Enum, auto
from typing import Optional


class ForkState(Enum):
    """Fork status in the MDP.

    Determines how honest miners allocate their hashrate when a fork exists.
    Directly maps to the paper's {irrelevant, relevant, active} states.
    """
    IRRELEVANT = auto()  # No competing blocks published
    RELEVANT = auto()    # Fork exists, γ fraction mine on attacker's block
    ACTIVE = auto()      # Attacker has published, competing with honest chain


class Action(Enum):
    """Available actions for the selfish miner.

    Each action has preconditions (validated by Environment):
        WAIT:     Always available
        ADOPT:    Always available (la > 0 makes it meaningful)
        OVERRIDE: Requires la > lh (attacker has longer chain)
        MATCH:    Requires la >= lh and la > 0
    """
    WAIT = auto()
    ADOPT = auto()
    OVERRIDE = auto()
    MATCH = auto()


@dataclass(frozen=True, slots=True)
class State:
    """MDP state tuple (la, lh, fork).

    Frozen and hashable for use as dictionary keys in policy lookup tables.

    Attributes:
        la: Attacker's chain length beyond fork (non-negative integer).
        lh: Honest chain length beyond fork (non-negative integer).
        fork: Current fork status.

    Invariants:
        - la >= 0, lh >= 0
        - fork == IRRELEVANT iff no blocks have been published by attacker
        - When la == 0 and lh == 0, fork must be IRRELEVANT (initial state)
    """
    la: int
    lh: int
    fork: ForkState

    def __post_init__(self):
        if self.la < 0 or self.lh < 0:
            raise ValueError(
                f"Chain lengths must be non-negative: la={self.la}, lh={self.lh}"
            )

    @property
    def is_initial(self) -> bool:
        """Check if this is the initial state (0, 0, irrelevant)."""
        return self.la == 0 and self.lh == 0 and self.fork == ForkState.IRRELEVANT

    def available_actions(self) -> list[Action]:
        """Return valid actions from this state.

        Follows the preconditions from Sapirshtein et al. Table 1:
        - WAIT: Always available
        - ADOPT: Always available (resets to initial state)
        - OVERRIDE: la > lh required
        - MATCH: la >= lh, la > 0, and fork not already ACTIVE
        """
        actions = [Action.WAIT, Action.ADOPT]

        if self.la > self.lh:
            actions.append(Action.OVERRIDE)

        if self.la >= self.lh and self.la > 0 and self.fork != ForkState.ACTIVE:
            actions.append(Action.MATCH)

        return actions

    def __repr__(self) -> str:
        fork_short = {
            ForkState.IRRELEVANT: "irr",
            ForkState.RELEVANT: "rel",
            ForkState.ACTIVE: "act",
        }
        return f"State({self.la}, {self.lh}, {fork_short[self.fork]})"


# Canonical initial state
INITIAL_STATE = State(la=0, lh=0, fork=ForkState.IRRELEVANT)
