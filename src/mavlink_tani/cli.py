"""CLI arayüzü: mavlink-tani ve python -m mavlink_tani."""
from __future__ import annotations

import argparse
import contextlib
import json
import sys
import time
from dataclasses import asdict

from .detector import detect_cusum, detect_iqr, detect_zscore
from .models import DetectorConfig, ReportMeta
from .parser import _parse_bin

_DETECTORS = {
    "zscore": detect_zscore,
    "iqr": detect_iqr,
    "cusum": detect_cusum,
}


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="mavlink-tani",
        description="MAVLink telemetri kayıtlarında anomali tespiti",
    )
    p.add_argument("dosya", help="Giriş dosyası (.bin veya .tlog)")
    p.add_argument("-o", "--output", help="JSON rapor çıktı yolu")
    p.add_argument(
        "--yontem",
        choices=["zscore", "iqr", "cusum", "hepsi"],
        default="hepsi",
        help="Kullanılacak yöntem (varsayılan: hepsi)",
    )
    p.add_argument(
        "--kanallar",
        nargs="*",
        metavar="KANAL",
        help="Yalnız bu kanalları analiz et (örn. GPS.speed ATT.Roll)",
    )
    p.add_argument(
        "--zscore-esik", type=float, default=3.0, dest="zscore_threshold"
    )
    p.add_argument(
        "--iqr-carpan", type=float, default=1.5, dest="iqr_multiplier"
    )
    p.add_argument(
        "--cusum-delta", type=float, default=0.5, dest="cusum_delta"
    )
    p.add_argument("--cusum-h", type=float, default=4.0, dest="cusum_h")
    return p


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    dosya: str = args.dosya
    if not (dosya.endswith(".bin") or dosya.endswith(".tlog")):
        print(
            f"Hata: desteklenmeyen format (yalnız .bin ve .tlog): {dosya}",
            file=sys.stderr,
        )
        return 1

    if dosya.endswith(".tlog"):
        print("Hata: .tlog desteği henüz eklenmedi", file=sys.stderr)
        return 1

    cfg = DetectorConfig(
        zscore_threshold=args.zscore_threshold,
        iqr_multiplier=args.iqr_multiplier,
        cusum_delta=args.cusum_delta,
        cusum_h=args.cusum_h,
    )
    kanal_filtresi = set(args.kanallar) if args.kanallar else None

    t0 = time.perf_counter()
    try:
        # pymavlink parser prints warnings to stdout; redirect to stderr
        with contextlib.redirect_stdout(sys.stderr):
            kanallar = _parse_bin(dosya, kanal_filtresi)
    except FileNotFoundError:
        print(f"Hata: dosya bulunamadı: {dosya}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"Hata: ayrıştırma başarısız: {exc}", file=sys.stderr)
        return 1

    if args.yontem == "hepsi":
        detektorler = list(_DETECTORS.values())
    else:
        detektorler = [_DETECTORS[args.yontem]]

    anomaliler: list = []
    for ch in kanallar.values():
        for det in detektorler:
            anomaliler.extend(det(ch, cfg))

    sure = time.perf_counter() - t0
    meta = ReportMeta(
        file=dosya,
        duration_s=round(sure, 3),
        channels_analyzed=len(kanallar),
    )
    rapor = {
        "meta": asdict(meta),
        "anomaliler": [asdict(a) for a in anomaliler],
    }

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(rapor, f, ensure_ascii=False, indent=2)
        print(f"Rapor yazıldı: {args.output}", file=sys.stderr)
    else:
        json.dump(rapor, sys.stdout, ensure_ascii=False, indent=2)
        print()

    n = len(anomaliler)
    print(
        f"{meta.channels_analyzed} kanal, {n} anomali ({sure:.3f}s)",
        file=sys.stderr,
    )
    return 0
