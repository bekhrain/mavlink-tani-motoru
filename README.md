# mavlink-tani-motoru

ArduPilot `.bin` ve MAVLink `.tlog` uçuş kayıtlarında Z-skoru, IQR ve CUSUM yöntemleriyle anomali tespit eden komut satırı aracı.

## Problem

İHA operatörleri ve araştırmacılar, uçuş sonrası kaza veya arıza analizini onlarca kanal ve binlerce ölçüm içeren günlük dosyasında elle görsel tarama yaparak gerçekleştirir. Mevcut araçlar (MAVProxy, Mission Planner) grafik tarama sunar; kısa süreli ama kritik sapmalar—ani motor kaybı, GPS atlaması, aşırı yalpa—çok kanallı grafiklerde gözden kaçar. Bu araç, her kanalı sayısal olarak tarar ve aykırı değerleri JSON raporuna yazar.

## Kurulum

```bash
git clone https://github.com/bekhrain/mavlink-tani-motoru
cd mavlink-tani-motoru
pip install -e .
```

## Örnek

`tests/unit/fixtures/short.bin` dosyası 5 GPS.speed kaydı içerir (1.5 → 7.5 m/s, sıkı artan zaman damgaları). Varsayılan eşikle (zscore=3.0) anomali üretmez; `--zscore-esik 1.0` ile iki uç değer tetiklenir.

```bash
python -m mavlink_tani tests/unit/fixtures/short.bin --zscore-esik 1.0 --yontem zscore
```

Stdout (JSON), stderr (pymavlink uyarıları + özet satırı):

```
bad msg at offset 104 unsupported operand type(s) for *: 'int' and 'NoneType'
bad msg at offset 119 unsupported operand type(s) for *: 'int' and 'NoneType'
... (benzer uyarılar — fixture'ın kısa format kaydından pymavlink kaynaklı; gerçek uçuş dosyalarında görülmez)
1 kanal, 2 anomali (≈0.035s)
```

```json
{
  "meta": {
    "file": "tests/unit/fixtures/short.bin",
    "duration_s": 0.035,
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

> Score hesabı: values=[1.5, 3.0, 4.5, 6.0, 7.5], mean=4.5, σ≈2.372; z(1.5)=z(7.5)≈1.265.
> `test_parser.py::test_parser_bin` bu verinin ayrıştırıldığını doğrular.

Raporu dosyaya yazmak veya belirli kanalları filtrelemek:

```bash
mavlink-tani ucus.bin --output rapor.json
mavlink-tani ucus.tlog --yontem cusum --kanallar ATT.Roll GPS.speed
mavlink-tani ucus.bin --zscore-esik 2.5 --iqr-carpan 2.0 --cusum-h 3.0
```

## Nasıl çalışır

```
dosya.bin / dosya.tlog
        │
        ▼
  ┌─────────────┐
  │   parser    │  pymavlink → {kanal: ChannelData}
  └──────┬──────┘  (ts sıkı artan; TimeUS/TimeMS kanal dışı)
         │ {MESAJ.ALAN: ChannelData}
         ▼
  ┌─────────────┐
  │  detector   │  Z-skoru │ IQR │ CUSUM → [Anomaly]
  └──────┬──────┘
         │ [Anomaly, ...]
         ▼
  ┌─────────────┐
  │     cli     │  JSON → stdout veya -o <dosya>
  └─────────────┘
```

Kanal adları `MESAJ.ALAN` biçimindedir (`GPS.speed`, `ATT.Roll`, `BARO.Alt` vb.).
Her kanal bağımsız işlenir; kanallar arası ilişki analizi yapılmaz.

## Ölçümler

Komut: `pytest tests/bench/ -v -s` — 3 tekrar ortancası. Makine: Windows 11 Enterprise, Python 3.14.6.

| Yöntem         | n = 1 000 | n = 5 000 | n = 10 000 |
|----------------|-----------|-----------|------------|
| Z-skoru        | 0.0007 s  | 0.0036 s  | 0.0061 s   |
| IQR            | 0.0001 s  | 0.0003 s  | 0.0006 s   |
| CUSUM          | 0.0008 s  | 0.0036 s  | 0.0079 s   |
| Üçü birden     | 0.0016 s  | 0.0074 s  | 0.0157 s   |

Her satır `tests/bench/test_benchmark.py` çıktısından alınmıştır.

## Sınırlar

- **Format**: yalnız `.bin` (ArduPilot DataFlash) ve `.tlog` (ham MAVLink ikili akışı). FrSky `.bin`, PX4 ULog, CSV desteklenmez.
- **Eşzamanlılık**: tek dosya, tek koşu; çok iş parçacıklı kullanım hedeflenmez.
- **Bellek**: her kanal tüm zaman serisini bellekte tutar; 1 000 kanal × 10 000 nokta ≈ 80 MB RAM beklenir.
- **İstatistik**: standart kütüphane (`statistics` modülü) kullanılır; makine öğrenmesi modeli yoktur.
- **Python sürümü**: 3.10+ gereklidir; PyPy test edilmemiştir.

## Lisans ve atıf

MIT — bkz. [LICENSE](LICENSE).

Bağımlılık: [`pymavlink`](https://github.com/ArduPilot/pymavlink) ≥ 2.4.0 (MIT lisansı; Andrew Tridgell ve ArduPilot ekibi).
