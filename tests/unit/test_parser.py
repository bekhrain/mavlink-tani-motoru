"""Parser birim testleri: bin, tlog, bilinmeyen uzantı."""
from __future__ import annotations

import struct
from pathlib import Path

import pytest

from mavlink_tani.parser import _parse_tlog, parse

_FIXTURES = Path(__file__).parent / "fixtures"


def test_parser_bin():
    result = parse(str(_FIXTURES / "short.bin"), None)
    assert "GPS.speed" in result
    assert len(result["GPS.speed"].values) == 5


def test_parser_tlog():
    result = parse(str(_FIXTURES / "short.tlog"), None)
    # SCALED_IMU.xacc: 5 kayıt beklenir
    assert "SCALED_IMU.xacc" in result
    assert len(result["SCALED_IMU.xacc"].values) == 5


def test_parser_unknown_ext():
    with pytest.raises(ValueError, match="Desteklenmeyen format"):
        parse("ucus.xyz", None)


# -- _parse_tlog filter dalı (satır 91) --

def test_tlog_filter_includes():
    result = _parse_tlog(str(_FIXTURES / "short.tlog"), {"SCALED_IMU.xacc"})
    assert "SCALED_IMU.xacc" in result
    assert len(result) == 1


def test_tlog_filter_excludes():
    result = _parse_tlog(str(_FIXTURES / "short.tlog"), {"OTHER.field"})
    assert "SCALED_IMU.xacc" not in result
    assert len(result) == 0


# -- _parse_tlog tekrar eden timestamp dalı (satır 101) --

def _write_dup_tlog(path: Path) -> None:
    """Üç mesajın hepsi aynı ts_us=1_000_000 ile yazılır; yalnız ilki alınmalı."""
    try:
        from pymavlink.dialects.v10 import ardupilotmega as dialect
    except ImportError:
        from pymavlink.dialects.v20 import ardupilotmega as dialect  # type: ignore[no-redef]
    mav = dialect.MAVLink(None)
    mav.srcSystem = 1
    mav.srcComponent = 1
    with open(path, "wb") as f:
        for i in range(3):
            msg = mav.scaled_imu_encode(
                time_boot_ms=0,
                xacc=(i + 1) * 981,
                yacc=0, zacc=-9810,
                xgyro=0, ygyro=0, zgyro=0,
                xmag=0, ymag=0, zmag=0,
            )
            f.write(struct.pack(">Q", 1_000_000))
            f.write(bytes(msg.pack(mav)))


def test_tlog_duplicate_timestamps(tmp_path):
    """Aynı zaman damgalı kayıtlarda yalnız ilki alınmalı."""
    tlog = tmp_path / "dup.tlog"
    _write_dup_tlog(tlog)
    result = _parse_tlog(str(tlog), None)
    for ch_data in result.values():
        assert len(ch_data.values) == 1
