"""MAVLink log dosyalarını ayrıştırır (.bin, .tlog)."""
from __future__ import annotations

from pymavlink.DFReader import DFReader_binary

from .models import ChannelData

_META_TYPES = frozenset(
    {"FMT", "FMTU", "MODE", "MSG", "PARM", "UNIT", "MULT", "STAT", "MOTB"}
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
