from fastapi import FastAPI
from fastapi.testclient import TestClient

from main import app


def test_app_is_fastapi_instance() -> None:
    assert isinstance(app, FastAPI)


def test_root_returns_service_status() -> None:
    client = TestClient(app)

    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {"message": "ml churn service is running"}
