import pandas as pd
import pytest
from sklearn.pipeline import Pipeline

from hw3.dataset import load_dataframe
from hw3.prediction import predict_churn
from hw3.schemas import FeatureVectorChurn, PredictionResponseChurn
from hw3.training import train_churn_model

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


@pytest.fixture(scope="module")
def pipeline() -> Pipeline:
    return train_churn_model(load_dataframe())


def expected_prediction(pipeline: Pipeline, vector: FeatureVectorChurn) -> dict[str, object]:
    frame = pd.DataFrame([vector.model_dump()])
    label = int(pipeline.predict(frame)[0])
    class_probabilities = pipeline.predict_proba(frame)[0]
    probabilities = {
        str(int(class_label)): float(probability)
        for class_label, probability in zip(pipeline.classes_, class_probabilities, strict=True)
    }
    return {"churn": label, "probabilities": probabilities}


def test_single_prediction_matches_pipeline(pipeline: Pipeline) -> None:
    vector = FeatureVectorChurn.model_validate(LOYAL_CLIENT)

    [response] = predict_churn(pipeline, [vector])
    expected = expected_prediction(pipeline, vector)

    assert isinstance(response, PredictionResponseChurn)
    assert response.churn == expected["churn"]
    assert response.probabilities == pytest.approx(expected["probabilities"])


def test_batch_prediction_preserves_order(pipeline: Pipeline) -> None:
    vectors = [
        FeatureVectorChurn.model_validate(LOYAL_CLIENT),
        FeatureVectorChurn.model_validate(RISKY_CLIENT),
    ]

    responses = predict_churn(pipeline, vectors)

    assert responses == [predict_churn(pipeline, [vector])[0] for vector in vectors]


def test_probabilities_are_valid(pipeline: Pipeline) -> None:
    vector = FeatureVectorChurn.model_validate(LOYAL_CLIENT)

    [response] = predict_churn(pipeline, [vector])

    assert set(response.probabilities) == {"0", "1"}
    assert all(0.0 <= probability <= 1.0 for probability in response.probabilities.values())
    assert sum(response.probabilities.values()) == pytest.approx(1.0)


def test_empty_batch_returns_empty(pipeline: Pipeline) -> None:
    assert predict_churn(pipeline, []) == []
