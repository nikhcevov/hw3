from collections.abc import Iterator
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from hw3.dataset import load_dataframe
from hw3.model_registry import clear_current_model, set_current_model
from hw3.model_store import ModelArtifact
from hw3.prediction import predict_churn
from hw3.schemas import FeatureVectorChurn
from hw3.training import evaluate_churn_model, train_churn_model
from main import app

client = TestClient(app)

LOYAL_CLIENT = {
    "monthly_fee": 9.99,
    "usage_hours": 30.0,
    "support_requests": 0,
    "account_age_months": 36,
    "failed_payments": 0,
    "region": "europe",
    "device_type": "desktop",
    "payment_method": "card",
    "autopay_enabled": 1,
}

AVERAGE_CLIENT = {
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

RISKY_CLIENT = {
    "monthly_fee": 29.99,
    "usage_hours": 2.0,
    "support_requests": 8,
    "account_age_months": 2,
    "failed_payments": 3,
    "region": "africa",
    "device_type": "mobile",
    "payment_method": "crypto",
    "autopay_enabled": 0,
}


@pytest.fixture(autouse=True)
def reset_registry() -> Iterator[None]:
    clear_current_model()
    yield
    clear_current_model()


@pytest.fixture(scope="module")
def artifact() -> ModelArtifact:
    frame = load_dataframe()
    pipeline = train_churn_model(frame)
    return ModelArtifact(
        pipeline=pipeline,
        metrics=evaluate_churn_model(pipeline, frame),
        trained_at=datetime(2026, 12, 11, 12, 0, tzinfo=UTC),
    )


@pytest.fixture
def trained_model(artifact: ModelArtifact) -> Iterator[ModelArtifact]:
    set_current_model(artifact)
    yield artifact
    clear_current_model()


def test_predict_single_returns_class_and_probabilities(trained_model: ModelArtifact) -> None:
    vector = FeatureVectorChurn.model_validate(LOYAL_CLIENT)
    expected = predict_churn(trained_model.pipeline, [vector])[0]

    response = client.post("/predict", json=LOYAL_CLIENT)

    assert response.status_code == 200
    body = response.json()
    assert isinstance(body, dict)
    assert set(body) == {"churn", "probabilities"}
    assert body["churn"] == expected.churn
    assert body["probabilities"] == pytest.approx(expected.probabilities)


def test_predict_batch_preserves_order(trained_model: ModelArtifact) -> None:
    payload = [LOYAL_CLIENT, RISKY_CLIENT, AVERAGE_CLIENT]
    expected = predict_churn(
        trained_model.pipeline,
        [FeatureVectorChurn.model_validate(item) for item in payload],
    )

    response = client.post("/predict", json=payload)

    assert response.status_code == 200
    body = response.json()
    assert isinstance(body, list)
    assert len(body) == 3
    for item, prediction in zip(body, expected, strict=True):
        assert item["churn"] == prediction.churn
        assert item["probabilities"] == pytest.approx(prediction.probabilities)


def test_predict_clients_get_different_probabilities(trained_model: ModelArtifact) -> None:
    response = client.post("/predict", json=[LOYAL_CLIENT, RISKY_CLIENT])

    body = response.json()
    assert body[0]["probabilities"] != body[1]["probabilities"]


def test_predict_empty_batch_returns_empty(trained_model: ModelArtifact) -> None:
    response = client.post("/predict", json=[])

    assert response.status_code == 200
    assert response.json() == []


def test_predict_without_model_returns_503() -> None:
    response = client.post("/predict", json=LOYAL_CLIENT)

    assert response.status_code == 503
    assert "POST /model/train" in response.json()["detail"]


def test_predict_single_validation_error() -> None:
    incomplete = {key: value for key, value in LOYAL_CLIENT.items() if key != "usage_hours"}

    response = client.post("/predict", json=incomplete)

    assert response.status_code == 422


def test_predict_batch_validation_error() -> None:
    response = client.post("/predict", json=[LOYAL_CLIENT, {"monthly_fee": 1.0}])

    assert response.status_code == 422


def test_openapi_documents_predict_examples() -> None:
    schema = client.get("/openapi.json").json()

    operation = schema["paths"]["/predict"]["post"]
    request_examples = operation["requestBody"]["content"]["application/json"]["examples"]
    response_examples = operation["responses"]["200"]["content"]["application/json"]["examples"]

    assert set(request_examples) == {"single", "batch"}
    assert set(response_examples) == {"single", "batch"}
    assert "503" in operation["responses"]
    assert "PredictionResponseChurn" in schema["components"]["schemas"]


def test_docs_page_is_available() -> None:
    assert client.get("/docs").status_code == 200
