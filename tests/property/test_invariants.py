"""Özellik (property) testleri: dedektör çıktısının değişmez kuralları."""
from __future__ import annotations

import pytest

from mavlink_tani.detector import detect_all, detect_cusum, detect_iqr, detect_zscore
from mavlink_tani.models import ChannelData, DetectorConfig


def _ch_ramp(n: int, outlier: float | None = None, name: str = "P.val") -> ChannelData:
    ts = [float(i) for i in range(n)]
    vals = [float(i) * 0.1 for i in range(n)]
    if outlier is not None and n > 0:
        vals[-1] = outlier
    return ChannelData(channel=name, timestamps=ts, values=vals, unit="")


# Kural 1: Z-skoru anomalilerinde score > threshold ───────────────────────────

@pytest.mark.parametrize("n,outlier,thresh", [
    (10, 1000.0, 2.0),
    (20, 500.0, 1.5),
    (100, 999.0, 2.5),
])
def test_zscore_score_always_exceeds_threshold(n, outlier, thresh):
    ch = _ch_ramp(n, outlier=outlier)
    for a in detect_zscore(ch, DetectorConfig(zscore_threshold=thresh)):
        assert a.score > a.threshold, f"n={n} score={a.score} threshold={a.threshold}"


# Kural 2: IQR anomalilerinde score > 0 ──────────────────────────────────────

@pytest.mark.parametrize("n,outlier", [
    (10, 1000.0),
    (20, -500.0),
    (50, 9999.0),
])
def test_iqr_score_always_positive(n, outlier):
    ch = _ch_ramp(n, outlier=outlier)
    for a in detect_iqr(ch, DetectorConfig(iqr_multiplier=1.5)):
        assert a.score > 0, f"n={n} score={a.score}"


# Kural 3: CUSUM anomalilerinde score > threshold ─────────────────────────────

@pytest.mark.parametrize("h,outlier", [
    (2.0, 100.0),
    (1.0, 50.0),
    (0.5, 20.0),
])
def test_cusum_score_always_exceeds_threshold(h, outlier):
    ts = [float(i) for i in range(20)]
    vals = [0.0] * 10 + [outlier] * 10
    ch = ChannelData(channel="P.v", timestamps=ts, values=vals, unit="")
    for a in detect_cusum(ch, DetectorConfig(cusum_delta=0.5, cusum_h=h)):
        assert a.score > a.threshold


# Kural 4: detect_all = tek tek dedektörlerin birleşimi ──────────────────────

def test_detect_all_equals_individual_union():
    ch = _ch_ramp(20, outlier=9999.0)
    cfg = DetectorConfig(
        zscore_threshold=1.0, iqr_multiplier=1.0, cusum_delta=0.5, cusum_h=1.0
    )
    expected = detect_zscore(ch, cfg) + detect_iqr(ch, cfg) + detect_cusum(ch, cfg)
    assert len(detect_all(ch, cfg)) == len(expected)


# Kural 5: boş kanal → hiçbir dedektör anomali döndürmez ────────────────────

def test_no_anomalies_for_empty_channel():
    ch = ChannelData(channel="E.v", timestamps=[], values=[], unit="")
    cfg = DetectorConfig(zscore_threshold=0.01, iqr_multiplier=0.01, cusum_h=0.01)
    assert detect_zscore(ch, cfg) == []
    assert detect_iqr(ch, cfg) == []
    assert detect_cusum(ch, cfg) == []


# Kural 6: sabit kanal → hiçbir dedektör anomali döndürmez ──────────────────

@pytest.mark.parametrize("n", [2, 5, 10, 100])
def test_no_anomalies_for_constant_channel(n):
    ts = [float(i) for i in range(n)]
    ch = ChannelData(channel="C.v", timestamps=ts, values=[42.0] * n, unit="")
    cfg = DetectorConfig()
    assert detect_zscore(ch, cfg) == []
    assert detect_iqr(ch, cfg) == []
    assert detect_cusum(ch, cfg) == []


# Kural 7: anomali channel adı kaynak kanalla aynı ───────────────────────────

def test_anomaly_channel_matches_input():
    ch = _ch_ramp(10, outlier=9999.0, name="MY.field")
    anomalies = detect_zscore(ch, DetectorConfig(zscore_threshold=1.0))
    assert len(anomalies) > 0
    for a in anomalies:
        assert a.channel == "MY.field"


# Kural 8: IQR aykırı değerler sınır dışında ────────────────────────────────

def test_iqr_anomalies_are_outside_bounds():
    import statistics

    ch = _ch_ramp(20, outlier=9999.0)
    cfg = DetectorConfig(iqr_multiplier=1.5)
    q1, _, q3 = statistics.quantiles(ch.values, n=4)
    iqr = q3 - q1
    lo = q1 - cfg.iqr_multiplier * iqr
    hi = q3 + cfg.iqr_multiplier * iqr
    for a in detect_iqr(ch, cfg):
        assert a.value < lo or a.value > hi
