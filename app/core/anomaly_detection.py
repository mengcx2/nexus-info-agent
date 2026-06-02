import numpy as np
from collections import deque
from typing import Tuple


class AnomalyDetector:
    def __init__(self, window_size: int = 50):
        self.window_size = window_size
        self.length_history = deque(maxlen=window_size)
        self.source_counts = {}

    def detect(self, title: str, source: str) -> Tuple[float, bool]:
        length = len(title)
        self.length_history.append(length)

        if len(self.length_history) < 5:
            return 0.0, False

        mean_len = np.mean(self.length_history)
        std_len = np.std(self.length_history) + 1e-8
        z_score = abs(length - mean_len) / std_len

        self.source_counts[source] = self.source_counts.get(source, 0) + 1
        total = sum(self.source_counts.values())
        source_ratio = self.source_counts[source] / total if total > 0 else 0
        expected_ratio = 1.0 / max(len(self.source_counts), 1)
        source_deviation = abs(source_ratio - expected_ratio)

        anomaly_score = round(0.6 * min(z_score / 3.0, 1.0) + 0.4 * min(source_deviation * 5, 1.0), 4)
        is_hotspot = anomaly_score > 0.7

        return anomaly_score, is_hotspot


anomaly_detector = AnomalyDetector()
