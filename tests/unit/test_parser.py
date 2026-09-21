"""Parser birim testleri: bin, tlog, bilinmeyen uzantı."""
from __future__ import annotations

from pathlib import Path

import pytest

from mavlink_tani.parser import parse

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
