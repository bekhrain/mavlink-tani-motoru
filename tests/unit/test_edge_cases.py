"""Kenar durumlar: boş girdi, sınır değer, bozuk veri, büyük veri (§5)."""
from __future__ import annotations

import json
import struct
from pathlib import Path
from unittest.mock import patch

import pytest

from mavlink_tani.cli import main
from mavlink_tani.detector import detect_cusum, detect_iqr, detect_zscore
from mavlink_tani.models import ChannelData, DetectorConfig

_FIXTURES = Path(__file__).parent / "fixtures"
_SHORT_BIN = str(_FIXTURES / "short.bin")


def _ch(values: list[float], name: str = "TEST.val") -> ChannelData:
    ts = [float(i) for i in range(len(values))]
    return ChannelData(channel=name, timestamps=ts, values=list(values), unit="")


# ── ChannelData sınır değerleri ──────────────────────────────────────────────

def test_channel_data_single_element():
    cd = ChannelData(channel="x", timestamps=[1.0], values=[5.0], unit="")
    assert len(cd.values) == 1


def test_channel_data_large():
    n = 10_000
    ts = [float(i) for i in range(n)]
    vals = [float(i) * 0.1 for i in range(n)]
    cd = ChannelData(channel="BIG.val", timestamps=ts, values=vals, unit="m")
    assert len(cd.values) == n


def test_channel_data_unicode_channel_name():
    cd = ChannelData(
        channel="KANAL.değer", timestamps=[1.0, 2.0], values=[0.1, 0.2], unit="°C"
    )
    assert "değer" in cd.channel


def test_channel_data_negative_timestamps_valid():
    cd = ChannelData(
        channel="x",
        timestamps=[-2.0, -1.0, 0.0, 1.0],
        values=[1.0, 2.0, 3.0, 4.0],
        unit="",
    )
    assert len(cd.timestamps) == 4


# ── Z-skoru kenar durumları ──────────────────────────────────────────────────

def test_zscore_two_equal_values_constant():
    assert detect_zscore(_ch([5.0, 5.0]), DetectorConfig()) == []


def test_zscore_two_values_outlier():
    ch = _ch([1.0, 1000.0])
    anomalies = detect_zscore(ch, DetectorConfig(zscore_threshold=0.5))
    assert len(anomalies) == 2


def test_zscore_negative_values():
    ch = _ch([-1.0, -1.1, -0.9, -1.0, -100.0])
    anomalies = detect_zscore(ch, DetectorConfig(zscore_threshold=1.5))
    assert any(a.value == -100.0 for a in anomalies)


def test_zscore_high_threshold_no_anomaly():
    ch = _ch([1.0, 1.0, 1.0, 1.0, 5.0])
    assert detect_zscore(ch, DetectorConfig(zscore_threshold=100.0)) == []


def test_zscore_score_exceeds_threshold():
    ch = _ch([1.0, 1.1, 0.9, 1.0, 1.1, 50.0])
    anomalies = detect_zscore(ch, DetectorConfig(zscore_threshold=2.0))
    for a in anomalies:
        assert a.score > a.threshold


# ── IQR kenar durumları ──────────────────────────────────────────────────────

def test_iqr_exactly_four_values():
    ch = _ch([1.0, 2.0, 3.0, 100.0])
    result = detect_iqr(ch, DetectorConfig(iqr_multiplier=1.5))
    assert isinstance(result, list)


def test_iqr_below_lower_bound():
    # IQR != 0 için farklı değerler gerekli; 6 farklı + 1 aykırı
    ch = _ch([-100.0, 0.0, 1.0, 2.0, 3.0, 4.0, 5.0])
    anomalies = detect_iqr(ch, DetectorConfig(iqr_multiplier=1.5))
    low = next((a for a in anomalies if a.value == -100.0), None)
    assert low is not None
    assert low.score > 0


def test_iqr_three_values_returns_empty():
    assert detect_iqr(_ch([1.0, 50.0, 100.0]), DetectorConfig()) == []


def test_iqr_all_scores_positive():
    ch = _ch([1.0, 1.0, 1.0, 1.0, 1.0, 100.0])
    for a in detect_iqr(ch, DetectorConfig(iqr_multiplier=1.5)):
        assert a.score > 0


# ── CUSUM kenar durumları ────────────────────────────────────────────────────

def test_cusum_negative_shift():
    ch = _ch([0.0] * 5 + [-20.0] * 5)
    anomalies = detect_cusum(ch, DetectorConfig(cusum_delta=0.5, cusum_h=2.0))
    assert len(anomalies) > 0


def test_cusum_reset_after_trigger():
    ch = _ch([0.0] * 5 + [20.0] * 5 + [0.0] * 5 + [20.0] * 5)
    anomalies = detect_cusum(ch, DetectorConfig(cusum_delta=0.5, cusum_h=2.0))
    assert len(anomalies) >= 2


def test_cusum_score_exceeds_threshold():
    ch = _ch([0.0] * 5 + [100.0] * 5)
    anomalies = detect_cusum(ch, DetectorConfig(cusum_delta=0.5, cusum_h=2.0))
    for a in anomalies:
        assert a.score > a.threshold


def test_cusum_two_values_constant():
    assert detect_cusum(_ch([5.0, 5.0]), DetectorConfig()) == []


# ── Parser: tekrarlı zaman damgası (line 49) ─────────────────────────────────

def _make_dup_ts_bin(path: Path) -> None:
    """İlk iki kayıt aynı TimeUS değerine sahip; ikincisi atlanmalı."""
    gps_type = 130
    gps_struct = struct.Struct("<Qf")
    gps_msg_len = 3 + gps_struct.size
    fmt_struct = struct.Struct("<BB4s16s64s")
    HEAD = bytes([0xA3, 0x95])
    FMT_TYPE = 0x80

    with open(path, "wb") as f:
        f.write(HEAD + bytes([FMT_TYPE]))
        f.write(
            fmt_struct.pack(
                gps_type, gps_msg_len, b"GPS", b"Qf", b"TimeUS,speed"
            )
        )
        f.write(HEAD + bytes([gps_type]))
        f.write(gps_struct.pack(1_000_000, 1.5))
        # Aynı TimeUS → ts <= ts_list[-1] → atla
        f.write(HEAD + bytes([gps_type]))
        f.write(gps_struct.pack(1_000_000, 2.0))
        # Geçerli kayıt
        f.write(HEAD + bytes([gps_type]))
        f.write(gps_struct.pack(2_000_000, 3.0))


def test_parse_bin_skips_duplicate_timestamp(tmp_path):
    from mavlink_tani.parser import _parse_bin

    p = tmp_path / "dup.bin"
    _make_dup_ts_bin(p)
    result = _parse_bin(str(p), None)
    assert len(result["GPS.speed"].values) == 2


# ── CLI kenar durumları ──────────────────────────────────────────────────────

def test_cli_parse_generic_exception(capsys):
    """Genel ayrıştırma hatası → ret=1."""
    with patch("mavlink_tani.cli.parse", side_effect=RuntimeError("bozuk")):
        ret = main(["herhangi.bin"])
    assert ret == 1


def test_cli_zscore_loop_body(capsys):
    """Düşük eşik → anomali üretir → yöntem kontrolü (test_cli.py:59 örtüşü)."""
    ret = main([_SHORT_BIN, "--zscore-esik", "0.01", "--yontem", "zscore"])
    assert ret == 0
    data = json.loads(capsys.readouterr().out)
    assert len(data["anomaliler"]) > 0
    for a in data["anomaliler"]:
        assert a["method"] == "zscore"


def test_cli_iqr_loop_body(capsys):
    """Düşük çarpan → anomali üretir → yöntem kontrolü (test_cli.py:67 örtüşü)."""
    ret = main([_SHORT_BIN, "--iqr-carpan", "0.01", "--yontem", "iqr"])
    assert ret == 0
    data = json.loads(capsys.readouterr().out)
    assert len(data["anomaliler"]) > 0
    for a in data["anomaliler"]:
        assert a["method"] == "iqr"


def test_cli_cusum_loop_body(capsys):
    """Düşük h → anomali üretir → yöntem kontrolü (test_cli.py:75 örtüşü)."""
    ret = main([_SHORT_BIN, "--cusum-h", "0.1", "--yontem", "cusum"])
    assert ret == 0
    data = json.loads(capsys.readouterr().out)
    assert len(data["anomaliler"]) > 0
    for a in data["anomaliler"]:
        assert a["method"] == "cusum"


def test_cli_custom_threshold_in_output(capsys):
    ret = main([_SHORT_BIN, "--zscore-esik", "0.5", "--yontem", "zscore"])
    assert ret == 0
    data = json.loads(capsys.readouterr().out)
    for a in data["anomaliler"]:
        assert a["threshold"] == pytest.approx(0.5)
