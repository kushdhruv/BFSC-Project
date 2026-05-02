"""
Selfish Mining Detection Engine
=================================

Standalone detector class that ingests block streams and flags selfish mining
using Z-score orphan anomaly + burst release detection.
"""

from __future__ import annotations
import numpy as np
import pandas as pd
from dataclasses import dataclass, field
from typing import Optional
from collections import deque


@dataclass
class AlertEvent:
    """Record of a detection alert."""
    timestamp: float
    block_height: int
    z_score: float
    burst_count: int
    orphan_rate: float
    confidence: float
    alert_type: str


@dataclass
class DetectionResult:
    """Aggregated detection results over a block stream."""
    total_blocks: int = 0
    alerts: list = field(default_factory=list)
    alert_windows: list = field(default_factory=list)
    max_z_score: float = 0.0
    max_burst: int = 0
    mean_orphan_rate: float = 0.0

    @property
    def num_alerts(self) -> int:
        return len(self.alerts)

    @property
    def alert_rate(self) -> float:
        if self.total_blocks == 0:
            return 0.0
        return self.num_alerts / self.total_blocks


class Detector:
    """Statistical anomaly detector for selfish mining.

    Uses two orthogonal signals:
    1. Z-Score Orphan Anomaly: rolling window orphan rate vs baseline
    2. Burst Release Detection: consecutive blocks from same miner within Δt

    Combined: ALERT = z_score_alert AND burst_alert

    Args:
        window_size: Rolling window size (default: 1000).
        z_threshold: Z-score threshold (default: 3.0).
        burst_threshold: Min burst blocks (default: 3).
        network_ping_time: Max inter-block time for burst (default: 10.0s).
        warmup_blocks: Blocks before detection starts (default: 500).
    """

    def __init__(self, window_size=1000, z_threshold=3.0,
                 burst_threshold=3, network_ping_time=10.0, warmup_blocks=500):
        self.window_size = window_size
        self.z_threshold = z_threshold
        self.burst_threshold = burst_threshold
        self.network_ping_time = network_ping_time
        self.warmup_blocks = warmup_blocks
        self._orphan_history: deque = deque(maxlen=window_size)
        self._recent_blocks: deque = deque(maxlen=100)
        self._blocks_processed: int = 0
        self._result = DetectionResult()
        self._baseline_mean: float = 0.0
        self._baseline_std: float = 0.01
        self._warmup_orphans: list = []

    def reset(self):
        self._orphan_history.clear()
        self._recent_blocks.clear()
        self._blocks_processed = 0
        self._result = DetectionResult()
        self._baseline_mean = 0.0
        self._baseline_std = 0.01
        self._warmup_orphans = []

    def _update_baseline(self, is_orphan):
        self._warmup_orphans.append(1.0 if is_orphan else 0.0)
        if len(self._warmup_orphans) >= self.warmup_blocks:
            arr = np.array(self._warmup_orphans)
            self._baseline_mean = float(np.mean(arr))
            self._baseline_std = max(float(np.std(arr)), 0.01)

    def _compute_z_score(self):
        if len(self._orphan_history) < 50:
            return 0.0
        current_rate = np.mean(list(self._orphan_history))
        return float((current_rate - self._baseline_mean) / self._baseline_std)

    def _detect_burst(self, block):
        miner = block.get('miner', 'unknown')
        timestamp = block.get('timestamp', 0.0)
        burst_count = 0
        for prev in reversed(list(self._recent_blocks)):
            if prev.get('miner') != miner:
                break
            dt = timestamp - prev.get('timestamp', 0.0)
            if 0 < dt < self.network_ping_time:
                burst_count += 1
            else:
                break
        return burst_count

    def process_block(self, block):
        self._blocks_processed += 1
        is_orphan = block.get('is_orphan', False)
        self._orphan_history.append(1.0 if is_orphan else 0.0)

        if self._blocks_processed <= self.warmup_blocks:
            self._update_baseline(is_orphan)
            self._recent_blocks.append(block)
            return None

        z_score = self._compute_z_score()
        z_alert = z_score > self.z_threshold
        burst_count = self._detect_burst(block)
        burst_alert = burst_count >= self.burst_threshold
        self._recent_blocks.append(block)

        alert = None
        if z_alert and burst_alert:
            confidence = min(1.0, (z_score / self.z_threshold) * 0.6 + 0.4)
            alert = AlertEvent(
                timestamp=block.get('timestamp', 0.0),
                block_height=block.get('height', 0),
                z_score=z_score, burst_count=burst_count,
                orphan_rate=float(np.mean(list(self._orphan_history))),
                confidence=confidence, alert_type='combined',
            )
        elif z_alert:
            confidence = min(0.6, z_score / (self.z_threshold * 2))
            alert = AlertEvent(
                timestamp=block.get('timestamp', 0.0),
                block_height=block.get('height', 0),
                z_score=z_score, burst_count=burst_count,
                orphan_rate=float(np.mean(list(self._orphan_history))),
                confidence=confidence, alert_type='z_score',
            )
        elif burst_alert:
            confidence = min(0.5, burst_count / (self.burst_threshold * 3))
            alert = AlertEvent(
                timestamp=block.get('timestamp', 0.0),
                block_height=block.get('height', 0),
                z_score=z_score, burst_count=burst_count,
                orphan_rate=float(np.mean(list(self._orphan_history))),
                confidence=confidence, alert_type='burst',
            )

        if alert:
            self._result.alerts.append(alert)
            self._result.max_z_score = max(self._result.max_z_score, z_score)
            self._result.max_burst = max(self._result.max_burst, burst_count)

        return alert

    def analyze_stream(self, block_stream):
        self.reset()
        for block in block_stream:
            self.process_block(block)
        self._result.total_blocks = self._blocks_processed
        if len(self._orphan_history) > 0:
            self._result.mean_orphan_rate = float(np.mean(list(self._orphan_history)))
        if self._result.alerts:
            windows = []
            start = self._result.alerts[0].block_height
            end = start
            for a in self._result.alerts[1:]:
                if a.block_height - end <= 10:
                    end = a.block_height
                else:
                    windows.append((start, end))
                    start = a.block_height
                    end = start
            windows.append((start, end))
            self._result.alert_windows = windows
        return self._result


def generate_honest_stream(num_blocks=10000, num_miners=10,
                           base_orphan_rate=0.01, seed=None):
    """Generate block stream from honest mining (no attack)."""
    rng = np.random.default_rng(seed)
    blocks = []
    t = 0.0
    for h in range(num_blocks):
        dt = rng.exponential(600)
        t += dt
        blocks.append({
            'height': h, 'timestamp': t,
            'miner': f"miner_{rng.integers(0, num_miners)}",
            'is_orphan': rng.random() < base_orphan_rate,
        })
    return blocks


def generate_attack_stream(num_blocks=10000, attack_start=3000, attack_end=7000,
                           attacker_name="attacker_pool", attack_orphan_rate=0.15,
                           normal_orphan_rate=0.01, burst_probability=0.3,
                           burst_size=4, num_honest_miners=9, seed=None):
    """Generate block stream with embedded selfish mining attack."""
    rng = np.random.default_rng(seed)
    blocks = []
    t = 0.0
    attack_windows = [(attack_start, attack_end)]

    for h in range(num_blocks):
        dt = rng.exponential(600)
        t += dt
        in_attack = attack_start <= h <= attack_end

        if in_attack:
            is_orphan = rng.random() < attack_orphan_rate
            if rng.random() < burst_probability:
                for b in range(burst_size - 1):
                    blocks.append({
                        'height': h, 'timestamp': t + b * 0.5,
                        'miner': attacker_name, 'is_orphan': False,
                    })
                miner = attacker_name
            else:
                miner = (attacker_name if rng.random() < 0.3
                         else f"miner_{rng.integers(0, num_honest_miners)}")
        else:
            is_orphan = rng.random() < normal_orphan_rate
            miner = f"miner_{rng.integers(0, num_honest_miners)}"

        blocks.append({
            'height': h, 'timestamp': t,
            'miner': miner, 'is_orphan': is_orphan,
        })

    return blocks, attack_windows
