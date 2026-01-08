from typing import Dict, List


def rolling_sum(values: List[float], window: int) -> float:
    if not values:
        return 0.0
    return float(sum(values[-window:]))


def rainfall_to_features(precip_mm: List[float]) -> Dict[str, float]:
    """
    Convert hourly precipitation (mm) into rolling features for the model.
    Expects precip ordered oldest -> newest.
    """
    return {
        "rolling_1h": rolling_sum(precip_mm, 1),
        "rolling_6h": rolling_sum(precip_mm, 6),
        "rolling_24h": rolling_sum(precip_mm, 24),
        "total_24h": rolling_sum(precip_mm, 24),
    }


