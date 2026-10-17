from __future__ import annotations

from fastapi.testclient import TestClient

from outreach.api.main import app


def test_health_returns_ok_with_problem_list() -> None:
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert isinstance(body["problems"], list)
