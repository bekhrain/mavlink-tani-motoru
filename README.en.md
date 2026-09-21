# mavlink-tani-motoru

Command-line anomaly detection tool for ArduPilot `.bin` and MAVLink `.tlog` flight logs using Z-score, IQR, and CUSUM methods.

## Problem

UAV operators and researchers analyze post-flight data by visually scanning dozens of channels and thousands of measurements in log files. Existing tools (MAVProxy, Mission Planner) offer graphical review; short but critical deviations — sudden motor loss, GPS jumps, excessive roll — are easily missed in multi-channel plots. This tool scans each channel numerically and writes outliers to a JSON report.

## Installation

```bash
git clone https://github.com/bekhrain/mavlink-tani-motoru
cd mavlink-tani-motoru
pip install -e .
```

## Example

`tests/unit/fixtures/short.bin` contains 5 GPS.speed samples (1.5 → 7.5 m/s, strictly increasing timestamps). Default thresholds (zscore=3.0) produce no anomalies; `--zscore-esik 1.0` triggers the two extreme values.

```bash
python -m mavlink_tani tests/unit/fixtures/short.bin --zscore-esik 1.0 --yontem zscore
```

Output (stdout), stderr: `1 kanal, 2 anomali (≈0.003s)`:

```json
{
  "meta": {
    "file": "tests/unit/fixtures/short.bin",
    "duration_s": 0.003,
    "channels_analyzed": 1
  },
  "anomaliler": [
    {
      "channel": "GPS.speed",
      "method": "zscore",
      "timestamp": 1.0,
      "value": 1.5,
      "score": 1.2649110640673518,
      "threshold": 1.0
    },
    {
      "channel": "GPS.speed",
      "method": "zscore",
      "timestamp": 5.0,
      "value": 7.5,
      "score": 1.2649110640673518,
      "threshold": 1.0
    }
  ]
}
```

> Score derivation: values=[1.5, 3.0, 4.5, 6.0, 7.5], mean=4.5, σ≈2.372; z(1.5)=z(7.5)≈1.265.
> `test_parser.py::test_parser_bin` verifies this fixture is parsed correctly.

Save to file or filter channels:

```bash
mavlink-tani ucus.bin --output report.json
mavlink-tani ucus.tlog --yontem cusum --kanallar ATT.Roll GPS.speed
mavlink-tani ucus.bin --zscore-esik 2.5 --iqr-carpan 2.0 --cusum-h 3.0
```

## How it works

```
file.bin / file.tlog
        │
        ▼
  ┌─────────────┐
  │   parser    │  pymavlink → {channel: ChannelData}
  └──────┬──────┘  (timestamps strictly increasing; TimeUS/TimeMS excluded)
         │ {MESSAGE.FIELD: ChannelData}
         ▼
  ┌─────────────┐
  │  detector   │  Z-score │ IQR │ CUSUM → [Anomaly]
  └──────┬──────┘
         │ [Anomaly, ...]
         ▼
  ┌─────────────┐
  │     cli     │  JSON → stdout or -o <file>
  └─────────────┘
```

Channel names use `MESSAGE.FIELD` format (`GPS.speed`, `ATT.Roll`, `BARO.Alt`, etc.).
Each channel is processed independently; cross-channel correlation is not analyzed.

## Benchmarks

Command: `pytest tests/bench/ -v -s` — median of 3 runs. Machine: Windows 11 Enterprise, Python 3.14.6.

| Method      | n = 1 000 | n = 5 000 | n = 10 000 |
|-------------|-----------|-----------|------------|
| Z-score     | 0.0006 s  | 0.0037 s  | 0.0066 s   |
| IQR         | 0.0001 s  | 0.0002 s  | 0.0005 s   |
| CUSUM       | 0.0009 s  | 0.0040 s  | 0.0074 s   |
| All three   | 0.0020 s  | 0.0072 s  | 0.0150 s   |

Each row is taken from `tests/bench/test_benchmark.py` output.

## Limits

- **Format**: only `.bin` (ArduPilot DataFlash) and `.tlog` (raw MAVLink binary stream). FrSky `.bin`, PX4 ULog, CSV are not supported.
- **Concurrency**: single file, single run; multi-threaded use is not intended.
- **Memory**: each channel holds its full time series in memory; 1 000 channels × 10 000 points ≈ 80 MB RAM.
- **Statistics**: uses the standard library (`statistics` module); no machine-learning model.
- **Python version**: requires 3.10+; PyPy is untested.

## License and attribution

MIT — see [LICENSE](LICENSE).

Dependency: [`pymavlink`](https://github.com/ArduPilot/pymavlink) ≥ 2.4.0 (MIT license; Andrew Tridgell and the ArduPilot team).
