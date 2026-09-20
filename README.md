# mavlink-tani-motoru

ArduPilot `.bin` ve `.tlog` uçuş kayıtlarında Z-skoru, IQR ve CUSUM yöntemleriyle
anomali tespiti yapan komut satırı aracı.

## Kurulum

```bash
pip install -e .
```

## Kullanım

```bash
python -m mavlink_tani ucus.bin
# veya
mavlink-tani ucus.bin --output rapor.json
```

## Bağımlılıklar

- `pymavlink>=2.4.0` — saf Python MAVLink ayrıştırıcı (MIT lisansı,
  <https://github.com/ArduPilot/pymavlink>).

## Kısıtlar

- Tek dosya, tek koşu; eşzamanlı çok kullanıcı hedeflenmez.
- Standart kütüphane istatistik işlevleri; makine öğrenmesi modeli yok.
- Desteklenen formatlar: `.bin` (ArduPilot DataFlash), `.tlog` (ham MAVLink ikili akışı).

## Lisans

MIT — bkz. [LICENSE](LICENSE).
