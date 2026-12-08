from fastapi.testclient import TestClient

from main import app

client = TestClient(app)

FEATURE_DATA = {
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


def test_predict_echoes_feature_vector() -> None:
    response = client.post("/predict", json=FEATURE_DATA)

    assert response.status_code == 200
    assert response.json() == FEATURE_DATA


def test_predict_requires_all_features() -> None:
    incomplete = {key: value for key, value in FEATURE_DATA.items() if key != "usage_hours"}

    response = client.post("/predict", json=incomplete)

    assert response.status_code == 422


def test_predict_rejects_invalid_feature_type() -> None:
    invalid = {**FEATURE_DATA, "support_requests": "many"}

    response = client.post("/predict", json=invalid)

    assert response.status_code == 422


def test_openapi_documents_predict_schema() -> None:
    schema = client.get("/openapi.json").json()

    operation = schema["paths"]["/predict"]["post"]
    request_ref = operation["requestBody"]["content"]["application/json"]["schema"]["$ref"]
    response_ref = operation["responses"]["200"]["content"]["application/json"]["schema"]["$ref"]

    assert request_ref.endswith("/FeatureVectorChurn")
    assert response_ref.endswith("/FeatureVectorChurn")
    assert set(schema["components"]["schemas"]["FeatureVectorChurn"]["properties"]) == set(
        FEATURE_DATA
    )


def test_day1_root_still_works() -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {"message": "ml churn service is running"}
