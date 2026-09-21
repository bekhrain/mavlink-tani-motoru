"""Birim test oturumu için fixture üreticiler."""
import struct
from pathlib import Path

import pytest

_FIXTURES = Path(__file__).parent / "fixtures"
_HEAD = bytes([0xA3, 0x95])
_FMT_TYPE = 0x80


def _create_short_tlog(path: Path) -> None:
    """5 SCALED_IMU kaydı içeren minimal .tlog fixture.

    Format: 8 byte big-endian uint64 (µs) + MAVLink v1 paketi.
    SCALED_IMU → SCALED_IMU.xacc kanalı (5 değer).
    """
    try:
        from pymavlink.dialects.v10 import ardupilotmega as dialect
    except ImportError:
        from pymavlink.dialects.v20 import (  # type: ignore[no-redef]
            ardupilotmega as dialect,
        )

    mav = dialect.MAVLink(None)
    mav.srcSystem = 1
    mav.srcComponent = 1

    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "wb") as f:
        for i in range(5):
            ts_us = (i + 1) * 1_000_000
            msg = mav.scaled_imu_encode(
                time_boot_ms=i * 1000,
                xacc=(i + 1) * 981,
                yacc=0,
                zacc=-9810,
                xgyro=0,
                ygyro=0,
                zgyro=0,
                xmag=0,
                ymag=0,
                zmag=0,
            )
            buf = msg.pack(mav)
            f.write(struct.pack(">Q", ts_us))
            f.write(bytes(buf))


def _create_short_bin(path: Path) -> None:
    """5 GPS.speed kaydı içeren minimal DataFlash binary (.bin) fixture.

    DataFlash binary formatı:
    - FMT (89 byte): başlık(3) + tip + uzunluk + isim(4s) + fmt(16s) + sütunlar(64s)
    - GPS (15 byte): başlık(3) + TimeUS(Q, 8B) + speed(f, 4B)
    """
    gps_type = 130
    gps_struct = struct.Struct("<Qf")
    gps_msg_len = 3 + gps_struct.size  # 3 + 12 = 15

    fmt_struct = struct.Struct("<BB4s16s64s")

    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "wb") as f:
        # GPS tipi için FMT kaydı
        f.write(_HEAD + bytes([_FMT_TYPE]))
        f.write(
            fmt_struct.pack(
                gps_type,
                gps_msg_len,
                b"GPS",
                b"Qf",
                b"TimeUS,speed",
            )
        )
        # 5 GPS.speed verisi (TimeUS sıkı artan: 1s, 2s, ..., 5s)
        for i in range(5):
            f.write(_HEAD + bytes([gps_type]))
            f.write(gps_struct.pack(1_000_000 * (i + 1), float(i + 1) * 1.5))


@pytest.fixture(scope="session", autouse=True)
def create_bin_fixture() -> None:
    """short.bin yoksa oluştur (oturum başında bir kez)."""
    dest = _FIXTURES / "short.bin"
    if not dest.exists():
        _create_short_bin(dest)


@pytest.fixture(scope="session", autouse=True)
def create_tlog_fixture() -> None:
    """short.tlog yoksa oluştur (oturum başında bir kez)."""
    dest = _FIXTURES / "short.tlog"
    if not dest.exists():
        _create_short_tlog(dest)
