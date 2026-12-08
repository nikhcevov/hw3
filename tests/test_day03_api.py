from fastapi.testclient import TestClient

from hw3.dataset import load_dataset
from hw3.schemas import DatasetRowChurn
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


def test_preview_returns_five_rows_by_default() -> None:
    response = client.get("/dataset/preview")

    assert response.status_code == 200
    assert response.json() == [row.model_dump() for row in load_dataset()[:5]]


def test_preview_honors_n() -> None:
    response = client.get("/dataset/preview?n=3")

    assert response.status_code == 200
    assert response.json() == [row.model_dump() for row in load_dataset()[:3]]


def test_preview_n_larger_than_dataset_returns_everything() -> None:
    response = client.get("/dataset/preview?n=10000")

    assert response.status_code == 200
    assert len(response.json()) == 2000


def test_preview_rejects_non_positive_n() -> None:
    assert client.get("/dataset/preview?n=0").status_code == 422
    assert client.get("/dataset/preview?n=-1").status_code == 422


def test_info_returns_dataset_statistics() -> None:
    response = client.get("/dataset/info")

    assert response.status_code == 200
    assert response.json() == {
        "rows": 2000,
        "columns": 10,
        "features": list(DatasetRowChurn.model_fields),
        "churn_distribution": {"0": 1597, "1": 403},
    }


def test_openapi_documents_dataset_endpoints() -> None:
    schema = client.get("/openapi.json").json()

    preview = schema["paths"]["/dataset/preview"]["get"]
    info = schema["paths"]["/dataset/info"]["get"]

    preview_items = preview["responses"]["200"]["content"]["application/json"]["schema"]["items"]
    info_ref = info["responses"]["200"]["content"]["application/json"]["schema"]["$ref"]

    assert preview_items["$ref"].endswith("/DatasetRowChurn")
    assert info_ref.endswith("/DatasetInfo")
    assert set(schema["components"]["schemas"]["DatasetInfo"]["properties"]) == {
        "rows",
        "columns",
        "features",
        "churn_distribution",
    }


def test_existing_endpoints_still_work() -> None:
    assert client.get("/").json() == {"message": "ml churn service is running"}
    assert client.post("/predict", json=PREDICT_PAYLOAD).json() == PREDICT_PAYLOAD
