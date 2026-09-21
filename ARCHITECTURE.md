# Mimari — mavlink-tani-motoru

## Kaynak ağacı

```
src/mavlink_tani/
├── models.py     — ChannelData, Anomaly, DetectorConfig, ReportMeta
├── parser.py     — .bin ve .tlog ayrıştırıcıları (_parse_bin, _parse_tlog, parse)
├── detector.py   — detect_zscore, detect_iqr, detect_cusum, detect_all
├── reporter.py   — build_report: bağımsız JSON rapor oluşturucu
├── cli.py        — main(argv): argparse + parse + detect + JSON çıktı
└── __main__.py   — python -m mavlink_tani giriş noktası
```

## Veri akışı

```
dosya.bin / dosya.tlog
        │
        ▼ parse(path, filter)
  ┌─────────────┐
  │   parser    │  pymavlink DFReader_binary / mavlink_connection
  └──────┬──────┘
         │ dict[str, ChannelData]
         │  anahtarlar: "MESAJ.ALAN" (örn. "GPS.speed", "ATT.Roll")
         │  zaman damgaları: sıkı monoton artan float (saniye)
         ▼
  ┌─────────────┐
  │  detector   │  her kanal için bağımsız
  └──────┬──────┘   detect_zscore(ch, cfg) → [Anomaly]
         │           detect_iqr(ch, cfg)    → [Anomaly]
         │           detect_cusum(ch, cfg)  → [Anomaly]
         │ [Anomaly, ...]
         ▼
  ┌─────────────┐
  │     cli     │  ReportMeta + anomaliler → JSON → stdout / dosya
  └─────────────┘
```

## Veri sınıfları (`models.py`)

| Sınıf | Alanlar | Kural |
|-------|---------|-------|
| `ChannelData` | channel, timestamps, values, unit | timestamps sıkı artan; len eşit olmalı |
| `Anomaly` | channel, method, timestamp, value, score, threshold | score > threshold her zaman |
| `DetectorConfig` | zscore_threshold=3.0, iqr_multiplier=1.5, cusum_delta=0.5, cusum_h=4.0 | varsayılanlar |
| `ReportMeta` | file, duration_s, channels_analyzed | CLI tarafından doldurulur |

## Ayrıştırıcı (`parser.py`)

`_parse_bin(path, filter)` — `DFReader_binary` ile DataFlash binary dosyasını okur.
- `FMT`, `FMTU`, `MODE`, `MSG` vb. meta mesajları atlanır.
- `msg._timestamp` zamansal koordinat olarak kullanılır (DFReader TimeUS/1e6).
- `filter` kümesi verilmişse yalnız eşleşen kanallar toplanır.
- Tekrarlayan ya da geriye giden `ts` olan kayıtlar atlanır (`ts <= ts_list[-1]`).

`_parse_tlog(path, filter)` — `mavutil.mavlink_connection` ile .tlog okur.
- `time_boot_ms`, `time_usec`, `time_unix_usec`, `TimeUS`, `TimeMS` alanları kanal olarak dahil edilmez.
- `BAD_DATA` mesajları atlanır.

## Dedektörler (`detector.py`)

**Z-skoru** (`detect_zscore`):
- n < 2 veya σ = 0 ise boş liste döner.
- |z| = |val − μ| / σ > `zscore_threshold` ise `Anomaly` üretir.

**IQR** (`detect_iqr`):
- n < 4 veya IQR = 0 ise boş liste döner.
- Sınırlar: lo = Q1 − k·IQR, hi = Q3 + k·IQR (k = `iqr_multiplier`).
- Score: `(val − hi) / IQR` ya da `(lo − val) / IQR` (her zaman > 0).

**CUSUM** (`detect_cusum`):
- n < 2 veya σ = 0 ise boş liste döner.
- S⁺ = max(0, S⁺ + z − δ), S⁻ = max(0, S⁻ − z − δ) (δ = `cusum_delta`).
- max(S⁺, S⁻) > h tetiklendiğinde Anomaly üretilir ve S⁺=S⁻=0 sıfırlanır.

## JSON rapor şeması (CLI çıktısı)

```json
{
  "meta": {
    "file": "<giriş dosyası yolu>",
    "duration_s": 0.015,
    "channels_analyzed": 47
  },
  "anomaliler": [
    {
      "channel": "GPS.speed",
      "method": "zscore",
      "timestamp": 142.5,
      "value": 28.4,
      "score": 4.21,
      "threshold": 3.0
    }
  ]
}
```

`reporter.build_report` CLI'den bağımsız olarak aynı verileri `anomaly_count` ve
`generated_at` alanlarıyla birlikte üretir.

## Test yapısı

```
tests/
├── unit/
│   ├── conftest.py          — short.bin ve short.tlog oturum fixture üreticileri
│   ├── test_models.py       — ChannelData doğrulama (uzunluk, monotonluk)
│   ├── test_parser.py       — bin/tlog ayrıştırma, bilinmeyen uzantı
│   ├── test_detector.py     — dedektör birim testleri
│   ├── test_cli.py          — CLI birim testleri (stdout JSON, filtre, yöntem)
│   ├── test_reporter.py     — reporter birim testleri
│   └── test_edge_cases.py   — kenar durum (negatif ts, dup ts, büyük veri)
├── property/
│   └── test_invariants.py   — 8 özellik testi (score/threshold kuralları)
└── bench/
    └── test_benchmark.py    — n=1k/5k/10k, 3-tekrar ortanca benchmark
```

## Bağımlılıklar

- **pymavlink ≥ 2.4.0** (MIT) — DataFlash ve MAVLink ayrıştırma. C uzantısı opsiyoneldir; saf Python yeterlidir.
- Python standart kütüphanesi: `statistics`, `argparse`, `json`, `dataclasses`, `struct`.
