"""Reporter birim testleri (madde 07)."""
from __future__ import annotations

import json

from mavlink_tani.models import Anomaly, ReportMeta
from mavlink_tani.reporter import build_report


def _meta() -> ReportMeta:
    return ReportMeta(file="test.bin", duration_s=0.1, channels_analyzed=2)


def _anomaly() -> Anomaly:
    return Anomaly(
        channel="GPS.speed",
        method="zscore",
        timestamp=1.0,
        value=5.0,
        score=3.5,
        threshold=3.0,
    )


def test_reporter_schema():
    result = json.loads(build_report([], _meta()))
    assert set(result.keys()) == {"meta", "anomaly_count", "anomalies", "generated_at"}


def test_reporter_anomaly_count():
    anomalies = [_anomaly(), _anomaly()]
    result = json.loads(build_report(anomalies, _meta()))
    assert result["anomaly_count"] == 2
    assert len(result["anomalies"]) == 2
