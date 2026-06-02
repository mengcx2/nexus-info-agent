import numpy as np
from collections import defaultdict, deque
from typing import Dict, List, Tuple
from statsmodels.tsa.stattools import grangercausalitytests


class CausalInference:
    def __init__(self, max_lag: int = 3, min_observations: int = 30):
        self.max_lag = max_lag
        self.min_observations = min_observations
        self.time_series: Dict[str, deque] = defaultdict(lambda: deque(maxlen=100))

    def add_observation(self, keyword: str, frequency: float):
        self.time_series[keyword].append(frequency)

    def test_causality(self, keyword_a: str, keyword_b: str) -> Dict:
        series_a = list(self.time_series.get(keyword_a, []))
        series_b = list(self.time_series.get(keyword_b, []))

        if len(series_a) < self.min_observations or len(series_b) < self.min_observations:
            return {"causal": False, "reason": "insufficient_data"}

        min_len = min(len(series_a), len(series_b))
        data = np.column_stack([series_a[:min_len], series_b[:min_len]])

        try:
            result = grangercausalitytests(data, maxlag=self.max_lag, verbose=False)
            p_values = [result[lag][0]["ssr_ftest"][1] for lag in range(1, self.max_lag + 1)]
            min_p = min(p_values)
            return {
                "causal": min_p < 0.05,
                "min_p_value": round(min_p, 4),
                "optimal_lag": p_values.index(min_p) + 1
            }
        except Exception:
            return {"causal": False, "reason": "test_failed"}

    def get_causal_pairs(self, keywords: List[str]) -> List[Dict]:
        pairs = []
        for i, ka in enumerate(keywords):
            for kb in keywords[i + 1:]:
                result = self.test_causality(ka, kb)
                if result.get("causal"):
                    pairs.append({"cause": ka, "effect": kb, **result})
        return pairs


causal_inference = CausalInference()
