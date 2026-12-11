from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from hw3.dataset import load_dataframe
from hw3.model_registry import clear_current_model, get_current_model
from hw3.model_store import ModelArtifact, save_churn_model
from hw3.training import evaluate_churn_model, train_churn_model
from main import app

client = TestClient(app)

PREDICT_PAYLOAD = {
    "monthly_fee": 19.99,
    "usage_hours": 21.48,
    "support_requests": 2,
    "account_age_months": 1,
    "failed_payments": 0,
    "region": "america",
    "device_type": "mobile",
    "payment_method": "card",
    "autopay_enabled": 1,
}


@pytest.fixture(autouse=True)
def isolated_model(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    path = tmp_path / "models" / "churn_model.joblib"
    monkeypatch.setattr("hw3.model_store.DEFAULT_MODEL_PATH", path)
    clear_current_model()
    yield path
    clear_current_model()


def make_artifact() -> ModelArtifact:
    frame = load_dataframe()
    pipeline = train_churn_model(frame)
    return ModelArtifact(
        pipeline=pipeline,
        metrics=evaluate_churn_model(pipeline, frame),
        trained_at=datetime(2026, 12, 11, 12, 0, tzinfo=UTC),
    )


def test_status_without_model() -> None:
    response = client.get("/model/status")

    assert response.status_code == 200
    assert response.json() == {
        "trained": False,
        "trained_at": None,
        "metrics": None,
    }


def test_train_saves_model_and_updates_status(isolated_model: Path) -> None:
    response = client.post("/model/train")

    assert response.status_code == 200
    assert isolated_model.is_file()
    assert get_current_model() is not None

    status = client.get("/model/status")
    body = status.json()
    assert status.status_code == 200
    assert body["trained"] is True
    assert body["metrics"] == response.json()
    assert body["trained_at"] is not None
    datetime.fromisoformat(body["trained_at"])


def test_startup_loads_saved_model(isolated_model: Path) -> None:
    artifact = make_artifact()
    save_churn_model(artifact, isolated_model)
    clear_current_model()

    with TestClient(app) as startup_client:
        response = startup_client.get("/model/status")

    body = response.json()
    assert response.status_code == 200
    assert body["trained"] is True
    assert body["trained_at"].startswith("2026-12-11T12:00:00")
    assert body["metrics"] == artifact.metrics.model_dump()


def test_startup_without_model_does_not_crash(isolated_model: Path) -> None:
    assert not isolated_model.exists()

    with TestClient(app) as startup_client:
        status = startup_client.get("/model/status")

    assert status.json()["trained"] is False


def test_startup_ignores_corrupt_model(isolated_model: Path) -> None:
    isolated_model.parent.mkdir(parents=True)
    isolated_model.write_text("broken joblib", encoding="utf-8")

    with TestClient(app) as startup_client:
        status = startup_client.get("/model/status")

    assert status.json()["trained"] is False


def test_openapi_documents_model_status() -> None:
    schema = client.get("/openapi.json").json()

    operation = schema["paths"]["/model/status"]["get"]
    response_ref = operation["responses"]["200"]["content"]["application/json"]["schema"]["$ref"]

    assert response_ref.endswith("/ModelStatus")
    assert set(schema["components"]["schemas"]["ModelStatus"]["properties"]) == {
        "trained",
        "trained_at",
        "metrics",
    }


def test_existing_endpoints_still_work() -> None:
    assert client.get("/").json() == {"message": "ml churn service is running"}
    assert client.post("/predict", json=PREDICT_PAYLOAD).json() == PREDICT_PAYLOAD
    assert len(client.get("/dataset/preview?n=1").json()) == 1
    assert client.get("/dataset/split-info").json()["train"]["rows"] == 1600
