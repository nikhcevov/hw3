from collections.abc import Iterator
from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from hw3.dataset import load_dataframe
from hw3.model_registry import clear_current_model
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
def isolated_model(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setattr("hw3.model_store.DEFAULT_MODEL_PATH", tmp_path / "churn_model.joblib")
    clear_current_model()
    yield
    clear_current_model()


def test_train_returns_metrics() -> None:
    frame = load_dataframe()
    pipeline = train_churn_model(frame)
    expected = evaluate_churn_model(pipeline, frame).model_dump()

    response = client.post("/model/train")

    assert response.status_code == 200
    assert response.json() == expected
    body = response.json()
    assert set(body) == {"accuracy", "f1"}
    assert 0.0 <= body["accuracy"] <= 1.0
    assert 0.0 <= body["f1"] <= 1.0
    assert body["accuracy"] > 0.5
    assert body["f1"] > 0.3


def test_train_is_deterministic() -> None:
    first = client.post("/model/train")
    second = client.post("/model/train")

    assert first.status_code == 200
    assert first.json() == second.json()


def test_train_missing_dataset_returns_404(monkeypatch) -> None:
    def missing_dataset() -> pd.DataFrame:
        raise FileNotFoundError

    monkeypatch.setattr("main.load_dataframe", missing_dataset)

    response = client.post("/model/train")

    assert response.status_code == 404
    assert response.json() == {"detail": "Dataset not found"}


def test_train_empty_dataset_returns_400(monkeypatch) -> None:
    monkeypatch.setattr("main.load_dataframe", pd.DataFrame)

    response = client.post("/model/train")

    assert response.status_code == 400
    assert response.json() == {"detail": "Dataset is empty"}


def test_openapi_documents_model_metrics() -> None:
    schema = client.get("/openapi.json").json()

    operation = schema["paths"]["/model/train"]["post"]
    response_ref = operation["responses"]["200"]["content"]["application/json"]["schema"]["$ref"]

    assert response_ref.endswith("/ModelMetrics")
    assert set(schema["components"]["schemas"]["ModelMetrics"]["properties"]) == {
        "accuracy",
        "f1",
    }


def test_existing_endpoints_still_work() -> None:
    assert client.get("/").json() == {"message": "ml churn service is running"}
    assert client.post("/predict", json=PREDICT_PAYLOAD).json() == PREDICT_PAYLOAD
    assert len(client.get("/dataset/preview?n=1").json()) == 1
    assert client.get("/dataset/split-info").json()["train"]["rows"] == 1600
