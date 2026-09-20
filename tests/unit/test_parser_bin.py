"""_parse_bin birim testleri (madde 03)."""
from pathlib import Path

from mavlink_tani.parser import _parse_bin

_FIXTURES = Path(__file__).parent / "fixtures"
_SHORT_BIN = str(_FIXTURES / "short.bin")


def test_parse_bin_gps_speed_found():
    result = _parse_bin(_SHORT_BIN, None)
    assert "GPS.speed" in result


def test_parse_bin_gps_speed_count():
    """Kabul kriteri: GPS.speed değer sayısı 5 olmalı."""
    result = _parse_bin(_SHORT_BIN, None)
    assert len(result["GPS.speed"].values) == 5


def test_parse_bin_gps_speed_timestamps_monotonic():
    result = _parse_bin(_SHORT_BIN, None)
    ts = result["GPS.speed"].timestamps
    assert all(ts[i] < ts[i + 1] for i in range(len(ts) - 1))


def test_parse_bin_filter_includes():
    result = _parse_bin(_SHORT_BIN, {"GPS.speed"})
    assert "GPS.speed" in result


def test_parse_bin_filter_excludes():
    result = _parse_bin(_SHORT_BIN, {"OTHER.field"})
    assert "GPS.speed" not in result
    assert len(result) == 0


def test_parse_bin_returns_channel_data_unit():
    result = _parse_bin(_SHORT_BIN, None)
    assert result["GPS.speed"].unit == ""


def test_parse_bin_channel_name_format():
    result = _parse_bin(_SHORT_BIN, None)
    for channel in result:
        assert "." in channel, f"Kanal adı MSG.ALAN biçiminde olmalı: {channel}"
