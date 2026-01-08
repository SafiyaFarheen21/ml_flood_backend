from fastapi.testclient import TestClient

from src.serve.app import app


def test_realtime_prediction_monkeypatch(monkeypatch):
    client = TestClient(app)

    def fake_fetch(lat, lon, past_hours=24, future_hours=24):  # noqa: ARG001
        return {
            "timestamps": [f"t{i}" for i in range(48)],
            "precip_mm": [1.0] * 48,
            "past_precip_mm": [1.0] * past_hours,
            "future_precip_mm": [1.0] * future_hours,
        }

    monkeypatch.setattr("src.serve.app.fetch_hourly_precip", fake_fetch)

    resp = client.get("/predict-realtime", params={"lat": 12.97, "lon": 77.59})
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert "flood_depth" in data
    assert "inundation_prob" in data
    assert "forecast" in data
    assert data["forecast"]["horizon_hours"] == 24


