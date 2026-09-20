"""Dedektör birim testleri (madde 04)."""
from mavlink_tani.detector import detect_all, detect_cusum, detect_iqr, detect_zscore
from mavlink_tani.models import ChannelData, DetectorConfig


def _ch(values: list[float], name: str = "TEST.val") -> ChannelData:
    ts = [float(i) for i in range(len(values))]
    return ChannelData(channel=name, timestamps=ts, values=list(values), unit="")


# --- Z-skoru ---

def test_zscore_detects_outlier():
    ch = _ch([1.0, 1.1, 0.9, 1.0, 1.1, 50.0])
    anomalies = detect_zscore(ch, DetectorConfig(zscore_threshold=2.0))
    assert any(a.value == 50.0 for a in anomalies)


def test_zscore_no_anomaly_normal():
    ch = _ch([1.0, 1.1, 0.9, 1.0, 1.1, 1.0])
    assert detect_zscore(ch, DetectorConfig()) == []


def test_zscore_empty():
    assert detect_zscore(_ch([]), DetectorConfig()) == []


def test_zscore_single():
    assert detect_zscore(_ch([5.0]), DetectorConfig()) == []


def test_zscore_constant():
    assert detect_zscore(_ch([3.0, 3.0, 3.0]), DetectorConfig()) == []


def test_zscore_method_label():
    ch = _ch([1.0, 1.0, 1.0, 1.0, 100.0])
    anomalies = detect_zscore(ch, DetectorConfig(zscore_threshold=1.0))
    assert all(a.method == "zscore" for a in anomalies)


# --- IQR ---

def test_iqr_detects_outlier():
    ch = _ch([1.0, 1.1, 0.9, 1.0, 1.1, 1.0, 100.0])
    anomalies = detect_iqr(ch, DetectorConfig(iqr_multiplier=1.5))
    assert any(a.value == 100.0 for a in anomalies)


def test_iqr_too_few():
    assert detect_iqr(_ch([1.0, 2.0, 3.0]), DetectorConfig()) == []


def test_iqr_constant():
    assert detect_iqr(_ch([5.0, 5.0, 5.0, 5.0, 5.0]), DetectorConfig()) == []


def test_iqr_method_label():
    ch = _ch([1.0, 1.0, 1.0, 1.0, 100.0])
    anomalies = detect_iqr(ch, DetectorConfig(iqr_multiplier=1.5))
    assert all(a.method == "iqr" for a in anomalies)


def test_iqr_score_positive():
    ch = _ch([1.0, 1.0, 1.0, 1.0, 1.0, 100.0])
    anomalies = detect_iqr(ch, DetectorConfig(iqr_multiplier=1.5))
    assert all(a.score > 0 for a in anomalies)


# --- CUSUM ---

def test_cusum_detects_shift():
    base = [0.0, 0.1, -0.1, 0.0, 0.1]
    shift = [10.0, 10.1, 9.9, 10.0, 10.1]
    ch = _ch(base + shift)
    anomalies = detect_cusum(ch, DetectorConfig(cusum_delta=0.5, cusum_h=2.0))
    assert len(anomalies) > 0


def test_cusum_empty():
    assert detect_cusum(_ch([]), DetectorConfig()) == []


def test_cusum_single():
    assert detect_cusum(_ch([1.0]), DetectorConfig()) == []


def test_cusum_constant():
    assert detect_cusum(_ch([5.0, 5.0, 5.0, 5.0]), DetectorConfig()) == []


def test_cusum_method_label():
    base = [0.0, 0.0, 0.0, 0.0, 0.0]
    shift = [100.0, 100.0, 100.0, 100.0, 100.0]
    ch = _ch(base + shift)
    anomalies = detect_cusum(ch, DetectorConfig(cusum_delta=0.5, cusum_h=2.0))
    assert all(a.method == "cusum" for a in anomalies)


# --- detect_all ---

def test_detect_all_returns_list():
    ch = _ch([1.0, 1.0, 1.0, 1.0, 100.0])
    result = detect_all(ch, DetectorConfig())
    assert isinstance(result, list)


def test_detect_all_covers_methods():
    ch = _ch([1.0, 1.0, 1.0, 1.0, 1.0, 100.0])
    cfg = DetectorConfig(zscore_threshold=1.5, iqr_multiplier=1.5, cusum_h=2.0)
    anomalies = detect_all(ch, cfg)
    methods = {a.method for a in anomalies}
    assert len(methods) >= 1
