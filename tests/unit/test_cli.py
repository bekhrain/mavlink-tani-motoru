"""CLI birim testleri (madde 05)."""
import json
from pathlib import Path

from mavlink_tani.cli import main

_FIXTURES = Path(__file__).parent / "fixtures"
_SHORT_BIN = str(_FIXTURES / "short.bin")


def test_cli_stdout_json(capsys):
    ret = main([_SHORT_BIN])
    assert ret == 0
    out = capsys.readouterr().out
    data = json.loads(out)
    assert "meta" in data
    assert "anomaliler" in data


def test_cli_meta_fields(capsys):
    ret = main([_SHORT_BIN])
    assert ret == 0
    data = json.loads(capsys.readouterr().out)
    assert data["meta"]["file"] == _SHORT_BIN
    assert data["meta"]["channels_analyzed"] >= 1
    assert data["meta"]["duration_s"] >= 0


def test_cli_output_file(tmp_path, capsys):
    out = tmp_path / "rapor.json"
    ret = main([_SHORT_BIN, "-o", str(out)])
    assert ret == 0
    assert out.exists()
    data = json.loads(out.read_text(encoding="utf-8"))
    assert "meta" in data
    assert "anomaliler" in data


def test_cli_unsupported_format(capsys):
    ret = main(["dosya.xyz"])
    assert ret == 1


def test_cli_missing_file(capsys):
    ret = main(["yok_dosya.bin"])
    assert ret == 1


def test_cli_tlog_not_implemented(capsys):
    ret = main(["ucus.tlog"])
    assert ret == 1


def test_cli_yontem_zscore(capsys):
    ret = main([_SHORT_BIN, "--yontem", "zscore"])
    assert ret == 0
    data = json.loads(capsys.readouterr().out)
    for a in data["anomaliler"]:
        assert a["method"] == "zscore"


def test_cli_yontem_iqr(capsys):
    ret = main([_SHORT_BIN, "--yontem", "iqr"])
    assert ret == 0
    data = json.loads(capsys.readouterr().out)
    for a in data["anomaliler"]:
        assert a["method"] == "iqr"


def test_cli_yontem_cusum(capsys):
    ret = main([_SHORT_BIN, "--yontem", "cusum"])
    assert ret == 0
    data = json.loads(capsys.readouterr().out)
    for a in data["anomaliler"]:
        assert a["method"] == "cusum"


def test_cli_kanal_filtresi(capsys):
    ret = main([_SHORT_BIN, "--kanallar", "GPS.speed"])
    assert ret == 0
    data = json.loads(capsys.readouterr().out)
    assert data["meta"]["channels_analyzed"] == 1


def test_cli_anomali_yapi(capsys):
    ret = main([_SHORT_BIN, "--zscore-esik", "0.1"])
    assert ret == 0
    data = json.loads(capsys.readouterr().out)
    for a in data["anomaliler"]:
        assert "channel" in a
        assert "method" in a
        assert "timestamp" in a
        assert "value" in a
        assert "score" in a
        assert "threshold" in a
