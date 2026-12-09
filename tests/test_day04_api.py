from fastapi.testclient import TestClient

from hw3.dataset import load_dataframe
from hw3.preprocessing import prepare_data, summarize_split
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


def test_split_info_returns_computed_statistics() -> None:
    expected = summarize_split(prepare_data(load_dataframe())).model_dump()

    response = client.get("/dataset/split-info")

    assert response.status_code == 200
    assert response.json() == expected
    assert response.json() == {
        "train": {
            "rows": 1600,
            "churn_distribution": {"0": 1278, "1": 322},
        },
        "test": {
            "rows": 400,
            "churn_distribution": {"0": 319, "1": 81},
        },
    }


def test_split_info_is_deterministic() -> None:
    first = client.get("/dataset/split-info").json()
    second = client.get("/dataset/split-info").json()

    assert first == second


def test_openapi_documents_split_info() -> None:
    schema = client.get("/openapi.json").json()

    operation = schema["paths"]["/dataset/split-info"]["get"]
    response_ref = operation["responses"]["200"]["content"]["application/json"]["schema"]["$ref"]

    assert response_ref.endswith("/DatasetSplitInfo")
    assert set(schema["components"]["schemas"]["DatasetSplitInfo"]["properties"]) == {
        "train",
        "test",
    }
    assert set(schema["components"]["schemas"]["SplitPart"]["properties"]) == {
        "rows",
        "churn_distribution",
    }


def test_existing_endpoints_still_work() -> None:
    assert client.get("/").json() == {"message": "ml churn service is running"}
    assert client.post("/predict", json=PREDICT_PAYLOAD).json() == PREDICT_PAYLOAD
    assert len(client.get("/dataset/preview?n=1").json()) == 1
    assert client.get("/dataset/info").json()["rows"] == 2000
