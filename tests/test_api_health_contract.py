from fastapi.testclient import TestClient

from admilab.api.app import create_app


def test_health_return_ok() -> None:
    client = TestClient(create_app())

    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "admilab-api",
        "version": "0.1.0",
    }