"""MAVLink log dosyalarını ayrıştırır (.bin, .tlog)."""
from __future__ import annotations

from pymavlink import mavutil
from pymavlink.DFReader import DFReader_binary

from .models import ChannelData

_META_TYPES = frozenset(
    {"FMT", "FMTU", "MODE", "MSG", "PARM", "UNIT", "MULT", "STAT", "MOTB"}
)

# .tlog mesajlarında zaman damgası alanları — kanal olarak dahil edilmez
_TLOG_TS_FIELDS = frozenset(
    {"time_boot_ms", "time_usec", "time_unix_usec", "TimeUS", "TimeMS"}
)


def _parse_bin(path: str, filter: set[str] | None) -> dict[str, ChannelData]:
    """ArduPilot DataFlash binary (.bin) dosyasını ayrıştırır.

    Her mesaj alanı için kanal adı 'MESAJ.ALAN' biçiminde oluşturulur.
    filter verilmişse yalnız o kanallar toplanır.
    """
    reader = DFReader_binary(path)
    raw: dict[str, tuple[list[float], list[float]]] = {}

    while True:
        msg = reader.recv_msg()
        if msg is None:
            break

        msg_type = msg.get_type()
        if msg_type in _META_TYPES:
            continue

        ts: float = msg._timestamp

        for field in msg._fieldnames:
            if field in ("TimeUS", "TimeMS"):
                continue
            channel = f"{msg_type}.{field}"
            if filter is not None and channel not in filter:
                continue
            try:
                val = float(getattr(msg, field))
            except (TypeError, ValueError, AttributeError):
                continue

            if channel not in raw:
                raw[channel] = ([], [])
            ts_list, val_list = raw[channel]
            # Sıkı monoton artan koşulunu koru; aynı veya daha eski kaydı atla
            if ts_list and ts <= ts_list[-1]:
                continue
            ts_list.append(ts)
            val_list.append(val)

    return {
        ch: ChannelData(channel=ch, timestamps=ts_list, values=val_list, unit="")
        for ch, (ts_list, val_list) in raw.items()
        if ts_list
    }


def _parse_tlog(path: str, filter: set[str] | None) -> dict[str, ChannelData]:
    """MAVLink telemetri akışı (.tlog) dosyasını ayrıştırır.

    Her mesaj alanı için kanal adı 'MESAJ.ALAN' biçiminde oluşturulur.
    filter verilmişse yalnız o kanallar toplanır.
    """
    conn = mavutil.mavlink_connection(path)
    raw: dict[str, tuple[list[float], list[float]]] = {}

    while True:
        msg = conn.recv_msg()
        if msg is None:
            break

        msg_type = msg.get_type()
        if msg_type in _META_TYPES or msg_type == "BAD_DATA":
            continue

        ts: float = getattr(msg, "_timestamp", 0.0) or 0.0

        for field in msg._fieldnames:
            if field in _TLOG_TS_FIELDS:
                continue
            channel = f"{msg_type}.{field}"
            if filter is not None and channel not in filter:
                continue
            try:
                val = float(getattr(msg, field))
            except (TypeError, ValueError, AttributeError):
                continue

            if channel not in raw:
                raw[channel] = ([], [])
            ts_list, val_list = raw[channel]
            if ts_list and ts <= ts_list[-1]:
                continue
            ts_list.append(ts)
            val_list.append(val)

    return {
        ch: ChannelData(channel=ch, timestamps=ts_list, values=val_list, unit="")
        for ch, (ts_list, val_list) in raw.items()
        if ts_list
    }


def parse(path: str, filter: set[str] | None) -> dict[str, ChannelData]:
    """Dosya uzantısına göre doğru ayrıştırıcıya yönlendirir.

    Bilinmeyen uzantıda ValueError fırlatır.
    """
    if path.endswith(".bin"):
        return _parse_bin(path, filter)
    elif path.endswith(".tlog"):
        return _parse_tlog(path, filter)
    else:
        raise ValueError(
            f"Desteklenmeyen format (yalnız .bin ve .tlog): {path!r}. "
            "Dosyanın .bin (ArduPilot DataFlash) veya .tlog (MAVLink telemetri) "
            "uzantılı olduğunu kontrol edin."
        )
