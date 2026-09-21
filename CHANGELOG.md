# Değişiklik Günlüğü

## [Yayınlanmamış]

### Düzeltildi
- CI tetikleyicisi `master` dalını da kapsayacak şekilde genişletildi (`main` + `master`).
- README benchmark değerleri `pytest tests/bench/ -v -s` çıktısıyla güncellendi (ortanca 3 tekrar).
- README örnek stderr çıktısı gerçek ölçüme (`≈0.035s`) güncellendi; pymavlink `bad msg` uyarıları belgelendi.
- `ornek/ornek.json` `duration_s` değeri gerçek ölçüm (0.035) ile eşleştirildi.

### Eklendi
- `reporter.py`: bağımsız JSON rapor oluşturucu (`build_report`); `anomaly_count` ve `generated_at` alanları içerir; CLI'den ayrı kullanılabilir.
- `tests/bench/test_benchmark.py`: Z-skoru, IQR, CUSUM ve `detect_all` için 3-tekrar ortanca benchmark testleri (n = 1 000 / 5 000 / 10 000).
- `tests/property/test_invariants.py`: 8 özellik testi — score/threshold ilişkisi, boş kanal, sabit kanal, `detect_all` birleşim kuralı, anomali kanal adı tutarlılığı.
- `tests/unit/test_edge_cases.py`: 20 kenar durum testi — negatif değer, tekrarlayan zaman damgası, büyük veri (10 000 nokta), Unicode kanal adı.
- `tests/unit/test_parser.py`: ayrıştırıcı birim testleri (`.bin`, `.tlog`, bilinmeyen uzantı).
- `tests/unit/test_reporter.py`: `build_report` birim testleri.
- `tests/unit/fixtures/short.tlog`: 5 SCALED_IMU.xacc kaydı içeren minimal `.tlog` test verisi.

### Değiştirildi
- `cli.py`: kanal filtresi (`--kanallar`), çıktı yolu (`-o`/`--output`) ve nanosaniye ölçümü (`time.perf_counter`) iyileştirildi; pymavlink uyarıları `stdout`'tan `stderr`'e yönlendiriliyor.
- `parser.py`: tekrarlayan veya geriye giden zaman damgası atlanıyor (`ts <= ts_list[-1]` koşulu); `.tlog`'da `time_boot_ms`, `time_usec`, `time_unix_usec` kanal dışı tutuluyor.
- `conftest.py` (tests/unit/): `short.tlog` fixture üreticisi eklendi; `scope="session"` ile oturum başında bir kez üretiliyor.

---

## 0.1.0 — 2026-09-20

### Eklendi
- Proje iskeleti: `pyproject.toml`, `src/mavlink_tani/`, `tests/`, ruff lint, GitHub Actions CI (Ubuntu + Windows; Python 3.10 + 3.12).
- Veri modeli (`models.py`): `ChannelData`, `Anomaly`, `DetectorConfig`, `ReportMeta` veri sınıfları; `ChannelData.__post_init__` uzunluk ve monotonluk doğrulaması.
- DataFlash `.bin` ayrıştırıcı (`_parse_bin`) ve minimal test fixture (`tests/unit/fixtures/short.bin`, 5 GPS.speed kaydı).
- Dedektörler (`detector.py`): `detect_zscore`, `detect_iqr`, `detect_cusum`, `detect_all`.
- CLI yüzeyi (`cli.py`, `__main__.py`): `mavlink-tani` komut adı ve `python -m mavlink_tani` giriş noktası.
- Bağımlılık: `pymavlink ≥ 2.4.0` (MIT lisansı; ArduPilot ekibi).
