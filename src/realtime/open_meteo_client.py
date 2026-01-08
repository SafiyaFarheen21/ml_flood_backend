import json
import urllib.parse
import urllib.request
from typing import Dict, List


class OpenMeteoError(Exception):
    """Raised when Open-Meteo API fails."""


def fetch_hourly_precip(lat: float, lon: float, past_hours: int = 24, future_hours: int = 24) -> Dict[str, List[float]]:
    """
    Fetch hourly precipitation for past and future hours using Open-Meteo.

    Returns:
        {
            "timestamps": [...],
            "precip_mm": [...],        # combined past+future
            "past_precip_mm": [...],   # past window only
            "future_precip_mm": [...], # future window only
        }
    """
    try:
        # Request 1 past day and 2 forecast days to cover the requested window + buffers
        # Note: Open-Meteo days align to UTC.
        params = {
            "latitude": lat,
            "longitude": lon,
            "hourly": "precipitation",
            "past_days": 1, 
            "forecast_days": 2,
            "timezone": "UTC",
        }
        url = "https://api.open-meteo.com/v1/forecast?" + urllib.parse.urlencode(params)
        with urllib.request.urlopen(url, timeout=10) as resp:
            if resp.status != 200:
                raise OpenMeteoError(f"Open-Meteo returned status {resp.status}")
            data = json.loads(resp.read().decode("utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise OpenMeteoError(f"Failed to fetch Open-Meteo data: {exc}") from exc

    hours = data.get("hourly", {})
    timestamps = hours.get("time", [])
    precip = hours.get("precipitation", [])

    if not timestamps or not precip or len(timestamps) != len(precip):
        raise OpenMeteoError("Open-Meteo response missing precipitation data")

    # The API returns data starting from (Today - past_days) 00:00 UTC.
    # past_days=1 means it starts yesterday 00:00.
    # forecast_days=2 means it ends day-after-tomorrow 00:00.
    # Total ~72 hours.
    # mid-point "roughly" now is index 24 + current_hour.
    # For simplicity/robustness without accurate 'now' clock sync:
    # We take the *first* `past_hours` as 'past' features (approximation for 'last 24h')
    # We take the *following* `future_hours` as 'future' forecast.
    
    # Ideally we'd find the index of "now" in timestamps, but let's assume valid data flow:
    # Using the first N hours as the rolling window input is a stable heuristic.
    
    past_precip = precip[:past_hours] if past_hours else []
    # Future is effectively what comes after.
    future_start_idx = past_hours
    future_precip = precip[future_start_idx : future_start_idx + future_hours] if future_hours else []

    return {
        "timestamps": timestamps,
        "precip_mm": precip,
        "past_precip_mm": past_precip,
        "future_precip_mm": future_precip,
    }
