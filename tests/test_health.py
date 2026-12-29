from fastapi.testclient import TestClient

from app import main

client = TestClient(main.app)


def test_health_is_ok_when_database_is_up(monkeypatch):
    monkeypatch.setattr(main, "database_is_up", lambda: True)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "up"}


def test_health_is_503_when_database_is_unreachable(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://nobody@127.0.0.1:1/none")
    response = client.get("/health")
    assert response.status_code == 503
    assert response.json()["database"] == "down"
