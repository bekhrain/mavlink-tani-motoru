"""Veri modeli: ChannelData, Anomaly, DetectorConfig, ReportMeta."""
from dataclasses import dataclass


@dataclass
class ChannelData:
    channel: str
    timestamps: list[float]
    values: list[float]
    unit: str

    def __post_init__(self) -> None:
        if len(self.timestamps) != len(self.values):
            raise ValueError(
                f"timestamps uzunluğu ({len(self.timestamps)}) values uzunluğuyla "
                f"({len(self.values)}) eşleşmiyor"
            )
        for i in range(1, len(self.timestamps)):
            if self.timestamps[i] <= self.timestamps[i - 1]:
                raise ValueError(
                    f"timestamps sıkı monoton artan olmalı: "
                    f"t[{i-1}]={self.timestamps[i-1]} >= t[{i}]={self.timestamps[i]}"
                )


@dataclass
class Anomaly:
    channel: str
    method: str
    timestamp: float
    value: float
    score: float
    threshold: float


@dataclass
class DetectorConfig:
    zscore_threshold: float = 3.0
    iqr_multiplier: float = 1.5
    cusum_delta: float = 0.5
    cusum_h: float = 4.0


@dataclass
class ReportMeta:
    file: str
    duration_s: float
    channels_analyzed: int
