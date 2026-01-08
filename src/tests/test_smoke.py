from fastapi.testclient import TestClient

from src.serve.app import app


client = TestClient(app)


def test_health() -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json().get("status") == "ok"


