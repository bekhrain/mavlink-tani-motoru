"""Anomali tespit algoritmaları: Z-skoru, IQR, CUSUM."""
from __future__ import annotations

import statistics

from .models import Anomaly, ChannelData, DetectorConfig


def detect_zscore(ch: ChannelData, cfg: DetectorConfig) -> list[Anomaly]:
    if len(ch.values) < 2:
        return []
    mu = statistics.mean(ch.values)
    sigma = statistics.stdev(ch.values)
    if sigma == 0:
        return []
    anomalies = []
    for ts, val in zip(ch.timestamps, ch.values):
        z = abs((val - mu) / sigma)
        if z > cfg.zscore_threshold:
            anomalies.append(
                Anomaly(
                    channel=ch.channel,
                    method="zscore",
                    timestamp=ts,
                    value=val,
                    score=z,
                    threshold=cfg.zscore_threshold,
                )
            )
    return anomalies


def detect_iqr(ch: ChannelData, cfg: DetectorConfig) -> list[Anomaly]:
    if len(ch.values) < 4:
        return []
    q1, _, q3 = statistics.quantiles(ch.values, n=4)
    iqr = q3 - q1
    if iqr == 0:
        return []
    lo = q1 - cfg.iqr_multiplier * iqr
    hi = q3 + cfg.iqr_multiplier * iqr
    anomalies = []
    for ts, val in zip(ch.timestamps, ch.values):
        if val < lo or val > hi:
            score = (val - hi) / iqr if val > hi else (lo - val) / iqr
            anomalies.append(
                Anomaly(
                    channel=ch.channel,
                    method="iqr",
                    timestamp=ts,
                    value=val,
                    score=score,
                    threshold=cfg.iqr_multiplier,
                )
            )
    return anomalies


def detect_cusum(ch: ChannelData, cfg: DetectorConfig) -> list[Anomaly]:
    if len(ch.values) < 2:
        return []
    mu = statistics.mean(ch.values)
    sigma = statistics.stdev(ch.values)
    if sigma == 0:
        return []
    s_pos = 0.0
    s_neg = 0.0
    anomalies = []
    for ts, val in zip(ch.timestamps, ch.values):
        z = (val - mu) / sigma
        s_pos = max(0.0, s_pos + z - cfg.cusum_delta)
        s_neg = max(0.0, s_neg - z - cfg.cusum_delta)
        score = max(s_pos, s_neg)
        if score > cfg.cusum_h:
            anomalies.append(
                Anomaly(
                    channel=ch.channel,
                    method="cusum",
                    timestamp=ts,
                    value=val,
                    score=score,
                    threshold=cfg.cusum_h,
                )
            )
            s_pos = 0.0
            s_neg = 0.0
    return anomalies


def detect_all(ch: ChannelData, cfg: DetectorConfig) -> list[Anomaly]:
    return detect_zscore(ch, cfg) + detect_iqr(ch, cfg) + detect_cusum(ch, cfg)
