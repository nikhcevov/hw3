import pytest
from pydantic import ValidationError

from hw3.schemas import DatasetRowChurn, FeatureVectorChurn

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

FEATURE_FIELDS = set(FEATURE_DATA)


def test_feature_vector_accepts_valid_data() -> None:
    vector = FeatureVectorChurn.model_validate(FEATURE_DATA)

    assert vector.model_dump() == FEATURE_DATA


def test_feature_vector_has_expected_fields() -> None:
    assert set(FeatureVectorChurn.model_fields) == FEATURE_FIELDS


def test_feature_vector_requires_all_fields() -> None:
    incomplete = {key: value for key, value in FEATURE_DATA.items() if key != "usage_hours"}

    with pytest.raises(ValidationError):
        FeatureVectorChurn.model_validate(incomplete)


def test_dataset_row_inherits_features_and_adds_churn() -> None:
    row = DatasetRowChurn.model_validate({**FEATURE_DATA, "churn": 1})

    assert row.model_dump() == {**FEATURE_DATA, "churn": 1}
    assert set(DatasetRowChurn.model_fields) == FEATURE_FIELDS | {"churn"}


def test_dataset_row_requires_churn() -> None:
    with pytest.raises(ValidationError):
        DatasetRowChurn.model_validate(FEATURE_DATA)


def test_feature_vector_has_no_churn_field() -> None:
    assert "churn" not in FeatureVectorChurn.model_fields
