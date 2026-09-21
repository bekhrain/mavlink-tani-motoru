"""Reporter: anomali listesinden JSON raporu oluşturur."""
from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime, timezone

from .models import Anomaly, ReportMeta


def build_report(anomalies: list[Anomaly], meta: ReportMeta) -> str:
    """ADR şemasına uyan UTF-8 JSON dizesi döner.

    Çıktı anahtarları: meta, anomaly_count, anomalies, generated_at.
    """
    report = {
        "meta": asdict(meta),
        "anomaly_count": len(anomalies),
        "anomalies": [asdict(a) for a in anomalies],
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
    return json.dumps(report, ensure_ascii=False, indent=2)
