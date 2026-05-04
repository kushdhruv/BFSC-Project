"""
Proof-of-Stake Validator Withholding Simulator
================================================

Adapts selfish mining concepts from PoW to Ethereum 2.0's Proof-of-Stake.

Key insight (Attack E from critical review):
    In Ethereum's PoS, validators propose blocks and attest to them.
    A malicious proposer can withhold attestation gossip to delay the
    competing proposer's block weight in LMD-GHOST fork choice. This
    is the PoS analogue of selfish mining's block withholding.

Architecture:
    - Slots: Time units (12 seconds each in Ethereum)
    - Epochs: 32 slots
    - Proposers: Selected per slot from validator set
    - Attesters: Committee votes on the chain head
    - Fork choice: LMD-GHOST (Latest Message Driven GHOST)

The attacker controls a fraction `stake_fraction` of validators and
can manipulate attestation timing to influence fork choice.
"""

from __future__ import annotations
import numpy as np
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class PoSConfig:
    """Configuration for PoS validator withholding simulation.

    Attributes:
        stake_fraction: Attacker's fraction of total stake (0, 0.5).
        num_validators: Total validators in the network.
        slots_per_epoch: Slots per epoch (Ethereum = 32).
        num_epochs: Number of epochs to simulate.
        attestation_delay: Slots the attacker delays attestation gossip.
        proposer_boost: Weight boost for timely proposers (Ethereum uses 40%).
        seed: Random seed.
    """
    stake_fraction: float = 0.30
    num_validators: int = 128
    slots_per_epoch: int = 32
    num_epochs: int = 10
    attestation_delay: int = 1   # slots of delayed attestation gossip
    proposer_boost: float = 0.40  # Ethereum's proposer boost fraction
    seed: Optional[int] = None

    @property
    def num_attacker_validators(self) -> int:
        return int(self.num_validators * self.stake_fraction)

    @property
    def num_honest_validators(self) -> int:
        return self.num_validators - self.num_attacker_validators

    def __post_init__(self):
        if not 0.0 < self.stake_fraction < 0.5:
            raise ValueError(f"stake_fraction must be in (0, 0.5), got {self.stake_fraction}")


@dataclass
class SlotResult:
    """Result for a single slot."""
    slot_number: int
    proposer_type: str          # 'attacker' or 'honest'
    block_included: bool        # Whether the block made it to canonical chain
    attestations_received: int  # Number of attestations for this block
    competing_attestations: int # Attestations for competing block
    was_reorged: bool           # Whether this slot's block was reorged out


@dataclass
class PoSResult:
    """Aggregate results from PoS simulation."""
    config: PoSConfig
    attacker_blocks_canonical: int = 0
    honest_blocks_canonical: int = 0
    attacker_blocks_proposed: int = 0
    honest_blocks_proposed: int = 0
    reorgs_caused: int = 0
    missed_slots: int = 0
    attacker_revenue: float = 0.0
    honest_revenue: float = 0.0
    slot_results: list = field(default_factory=list)

    @property
    def total_canonical(self) -> int:
        return self.attacker_blocks_canonical + self.honest_blocks_canonical

    @property
    def reorg_rate(self) -> float:
        total = self.attacker_blocks_proposed + self.honest_blocks_proposed
        return self.reorgs_caused / total if total > 0 else 0.0


class PoSWithholdingSimulator:
    """Simulates validator withholding attack in Ethereum PoS.

    Attack mechanism:
    1. When the attacker is the proposer, they propose normally.
    2. When the next slot's proposer is honest, the attacker withholds
       attestations for that honest block.
    3. The honest block gets fewer attestations → lower LMD-GHOST weight.
    4. If the attacker proposes in the slot after, their block can reorg
       the honest block out, because it has more attestation weight.

    The simulation tracks:
    - Proposer selection (proportional to stake)
    - Attestation committee votes
    - LMD-GHOST weight calculation
    - Reorg success/failure

    Args:
        config: PoSConfig with validator parameters.
    """

    def __init__(self, config: PoSConfig):
        self.config = config
        self._rng = np.random.default_rng(config.seed)

    def run(self) -> PoSResult:
        """Execute the PoS withholding simulation."""
        cfg = self.config
        result = PoSResult(config=cfg)
        total_slots = cfg.slots_per_epoch * cfg.num_epochs

        # Proposer schedule: proportional to stake
        proposer_schedule = []
        for s in range(total_slots):
            is_attacker_proposer = self._rng.random() < cfg.stake_fraction
            proposer_schedule.append('attacker' if is_attacker_proposer else 'honest')

        # Simulate each slot
        for s in range(total_slots):
            proposer = proposer_schedule[s]

            # Committee size for this slot (simplified: all validators attest)
            n_atk_attesters = cfg.num_attacker_validators
            n_hon_attesters = cfg.num_honest_validators

            if proposer == 'attacker':
                result.attacker_blocks_proposed += 1

                # Attacker proposes on time → gets proposer boost + all attestations
                attestations = n_atk_attesters + n_hon_attesters
                competing = 0  # No competing block

                # Check if attacker can reorg the previous honest block
                if s > 0 and proposer_schedule[s - 1] == 'honest':
                    # Previous honest block may have been weakened
                    prev_slot = result.slot_results[-1] if result.slot_results else None
                    if prev_slot and prev_slot.proposer_type == 'honest':
                        # Attacker withheld attestations from previous slot
                        # The honest block only got honest attestations (attacker withheld)
                        honest_prev_weight = prev_slot.attestations_received
                        attacker_weight = attestations + int(cfg.proposer_boost * cfg.num_validators)

                        if attacker_weight > honest_prev_weight:
                            # Reorg: attacker's block replaces the honest block
                            result.reorgs_caused += 1
                            result.honest_blocks_canonical -= 1
                            result.attacker_blocks_canonical += 1
                            if prev_slot:
                                prev_slot.was_reorged = True

                result.attacker_blocks_canonical += 1
                slot_res = SlotResult(
                    slot_number=s,
                    proposer_type='attacker',
                    block_included=True,
                    attestations_received=attestations,
                    competing_attestations=competing,
                    was_reorged=False,
                )

            else:
                result.honest_blocks_proposed += 1

                # Honest proposer: attacker withholds attestations
                # Honest block only gets attestations from honest validators
                honest_attestations = n_hon_attesters
                # Some honest attesters may have been delayed
                if cfg.attestation_delay > 0:
                    # A fraction of honest attesters are confused by the delay
                    delayed_fraction = min(0.3, cfg.attestation_delay * 0.15)
                    honest_attestations = int(n_hon_attesters * (1 - delayed_fraction))

                result.honest_blocks_canonical += 1
                slot_res = SlotResult(
                    slot_number=s,
                    proposer_type='honest',
                    block_included=True,
                    attestations_received=honest_attestations,
                    competing_attestations=n_atk_attesters,
                    was_reorged=False,
                )

            result.slot_results.append(slot_res)

        # Compute revenue
        total_canonical = max(1, result.total_canonical)
        result.attacker_revenue = result.attacker_blocks_canonical / total_canonical
        result.honest_revenue = result.honest_blocks_canonical / total_canonical

        return result

    def run_monte_carlo(self, num_episodes: int = 20) -> dict:
        """Run multiple episodes and aggregate."""
        atk_revenues = []
        reorg_rates = []

        for i in range(num_episodes):
            cfg = PoSConfig(
                stake_fraction=self.config.stake_fraction,
                num_validators=self.config.num_validators,
                slots_per_epoch=self.config.slots_per_epoch,
                num_epochs=self.config.num_epochs,
                attestation_delay=self.config.attestation_delay,
                proposer_boost=self.config.proposer_boost,
                seed=(self.config.seed + i) if self.config.seed else None,
            )
            sim = PoSWithholdingSimulator(cfg)
            res = sim.run()
            atk_revenues.append(res.attacker_revenue)
            reorg_rates.append(res.reorg_rate)

        atk_revenues = np.array(atk_revenues)
        reorg_rates = np.array(reorg_rates)

        return {
            'mean_attacker_revenue': float(np.mean(atk_revenues)),
            'std_attacker_revenue': float(np.std(atk_revenues, ddof=1)),
            'mean_reorg_rate': float(np.mean(reorg_rates)),
            'stake_fraction': self.config.stake_fraction,
            'profitable': float(np.mean(atk_revenues)) > self.config.stake_fraction,
            'revenue_amplification': float(np.mean(atk_revenues)) / self.config.stake_fraction,
        }
