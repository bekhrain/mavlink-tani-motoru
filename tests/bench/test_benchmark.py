"""Benchmark testleri: üç tekrar, ortanca süre kaydedilir (ANAYASA §5)."""
from __future__ import annotations

import statistics
import time

import pytest

from mavlink_tani.detector import detect_all, detect_cusum, detect_iqr, detect_zscore
from mavlink_tani.models import ChannelData, DetectorConfig


def _large_ch(n: int, outlier_every: int = 100) -> ChannelData:
    ts = [float(i) for i in range(n)]
    vals = [float(i % 10) * 0.1 for i in range(n)]
    for i in range(0, n, outlier_every):
        vals[i] = 9999.0
    return ChannelData(channel="BIG.val", timestamps=ts, values=vals, unit="")


def _median_3(func, *args) -> tuple[list[float], float]:
    times = []
    for _ in range(3):
        t0 = time.perf_counter()
        func(*args)
        times.append(time.perf_counter() - t0)
    return times, statistics.median(times)


@pytest.mark.parametrize("n", [1_000, 5_000, 10_000])
def test_bench_zscore(n, capsys):
    ch = _large_ch(n)
    cfg = DetectorConfig()
    times, med = _median_3(detect_zscore, ch, cfg)
    with capsys.disabled():
        print(
            f"\nbench_zscore n={n}: "
            f"{times[0]:.4f}s {times[1]:.4f}s {times[2]:.4f}s"
            f" (ortanca={med:.4f}s)"
        )
    assert med < 1.0, f"n={n} ortanca={med:.4f}s ≥ 1s"


@pytest.mark.parametrize("n", [1_000, 5_000, 10_000])
def test_bench_iqr(n, capsys):
    ch = _large_ch(n)
    cfg = DetectorConfig()
    times, med = _median_3(detect_iqr, ch, cfg)
    with capsys.disabled():
        print(
            f"\nbench_iqr n={n}: "
            f"{times[0]:.4f}s {times[1]:.4f}s {times[2]:.4f}s"
            f" (ortanca={med:.4f}s)"
        )
    assert med < 1.0, f"n={n} ortanca={med:.4f}s ≥ 1s"


@pytest.mark.parametrize("n", [1_000, 5_000, 10_000])
def test_bench_cusum(n, capsys):
    ch = _large_ch(n)
    cfg = DetectorConfig()
    times, med = _median_3(detect_cusum, ch, cfg)
    with capsys.disabled():
        print(
            f"\nbench_cusum n={n}: "
            f"{times[0]:.4f}s {times[1]:.4f}s {times[2]:.4f}s"
            f" (ortanca={med:.4f}s)"
        )
    assert med < 1.0, f"n={n} ortanca={med:.4f}s ≥ 1s"


@pytest.mark.parametrize("n", [1_000, 5_000, 10_000])
def test_bench_detect_all(n, capsys):
    ch = _large_ch(n)
    cfg = DetectorConfig()
    times, med = _median_3(detect_all, ch, cfg)
    with capsys.disabled():
        print(
            f"\nbench_detect_all n={n}: "
            f"{times[0]:.4f}s {times[1]:.4f}s {times[2]:.4f}s"
            f" (ortanca={med:.4f}s)"
        )
    assert med < 1.0, f"n={n} ortanca={med:.4f}s ≥ 1s"
