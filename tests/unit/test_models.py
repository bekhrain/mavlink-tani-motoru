import pytest

from mavlink_tani.models import Anomaly, ChannelData, DetectorConfig, ReportMeta


def test_channel_data_valid():
    cd = ChannelData(
        channel="GPS.speed",
        timestamps=[1.0, 2.0, 3.0],
        values=[10.0, 11.0, 12.0],
        unit="m/s",
    )
    assert len(cd.values) == 3


def test_channel_data_empty():
    cd = ChannelData(channel="x", timestamps=[], values=[], unit="?")
    assert len(cd.values) == 0


def test_channel_data_length_mismatch():
    with pytest.raises(ValueError):
        ChannelData(channel="x", timestamps=[1.0, 2.0], values=[1.0], unit="m/s")


def test_channel_data_not_monotonic():
    with pytest.raises(ValueError):
        ChannelData(channel="x", timestamps=[2.0, 1.0], values=[1.0, 2.0], unit="m/s")


def test_channel_data_equal_timestamps():
    with pytest.raises(ValueError):
        ChannelData(channel="x", timestamps=[1.0, 1.0], values=[1.0, 2.0], unit="m/s")


def test_anomaly_fields():
    a = Anomaly(
        channel="GPS.speed",
        method="zscore",
        timestamp=1.0,
        value=99.0,
        score=4.2,
        threshold=3.0,
    )
    assert a.method == "zscore"
    assert a.score >= a.threshold


def test_detector_config_defaults():
    cfg = DetectorConfig()
    assert cfg.zscore_threshold == 3.0
    assert cfg.iqr_multiplier == 1.5
    assert cfg.cusum_delta == 0.5
    assert cfg.cusum_h == 4.0


def test_detector_config_custom():
    cfg = DetectorConfig(
        zscore_threshold=2.5, iqr_multiplier=2.0, cusum_delta=1.0, cusum_h=5.0
    )
    assert cfg.zscore_threshold == 2.5


def test_report_meta_fields():
    meta = ReportMeta(file="uçuş.bin", duration_s=120.5, channels_analyzed=3)
    assert meta.channels_analyzed == 3
    assert meta.duration_s == 120.5


def test_import_all():
    assert ChannelData
    assert Anomaly
    assert DetectorConfig
    assert ReportMeta
