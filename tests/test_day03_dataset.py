import csv
from pathlib import Path

import pytest

from hw3.dataset import DEFAULT_DATASET_PATH, build_dataset_info, load_dataset
from hw3.schemas import DatasetRowChurn

HEADER = [
    "monthly_fee",
    "usage_hours",
    "support_requests",
    "account_age_months",
    "failed_payments",
    "region",
    "device_type",
    "payment_method",
    "autopay_enabled",
    "churn",
]

CUSTOM_ROWS = [
    {
        "monthly_fee": "9.99",
        "usage_hours": "27.92",
        "support_requests": "1",
        "account_age_months": "14",
        "failed_payments": "1",
        "region": "america",
        "device_type": "desktop",
        "payment_method": "card",
        "autopay_enabled": "1",
        "churn": "1",
    },
    {
        "monthly_fee": "19.50",
        "usage_hours": "4.25",
        "support_requests": "0",
        "account_age_months": "2",
        "failed_payments": "0",
        "region": "europe",
        "device_type": "mobile",
        "payment_method": "paypal",
        "autopay_enabled": "0",
        "churn": "0",
    },
]


def test_default_dataset_path_points_to_data_file() -> None:
    expected = Path(__file__).parents[1] / "data" / "churn_dataset.csv"

    assert expected == DEFAULT_DATASET_PATH
    assert DEFAULT_DATASET_PATH.is_file()


def test_load_dataset_reads_all_rows() -> None:
    rows = load_dataset()

    assert len(rows) == 2000
    assert all(isinstance(row, DatasetRowChurn) for row in rows)
    assert rows[0].model_dump() == {
        "monthly_fee": 9.99,
        "usage_hours": 27.92,
        "support_requests": 1,
        "account_age_months": 14,
        "failed_payments": 1,
        "region": "america",
        "device_type": "desktop",
        "payment_method": "card",
        "autopay_enabled": 1,
        "churn": 1,
    }
    assert isinstance(rows[0].monthly_fee, float)
    assert isinstance(rows[0].support_requests, int)


def test_load_dataset_accepts_custom_csv(tmp_path: Path) -> None:
    path = tmp_path / "tiny.csv"
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=HEADER)
        writer.writeheader()
        writer.writerows(CUSTOM_ROWS)

    rows = load_dataset(path)

    assert [row.model_dump() for row in rows] == [
        {
            "monthly_fee": 9.99,
            "usage_hours": 27.92,
            "support_requests": 1,
            "account_age_months": 14,
            "failed_payments": 1,
            "region": "america",
            "device_type": "desktop",
            "payment_method": "card",
            "autopay_enabled": 1,
            "churn": 1,
        },
        {
            "monthly_fee": 19.5,
            "usage_hours": 4.25,
            "support_requests": 0,
            "account_age_months": 2,
            "failed_payments": 0,
            "region": "europe",
            "device_type": "mobile",
            "payment_method": "paypal",
            "autopay_enabled": 0,
            "churn": 0,
        },
    ]


def test_load_dataset_missing_file(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        load_dataset(tmp_path / "missing.csv")


def test_build_dataset_info_uses_actual_counts() -> None:
    info = build_dataset_info(load_dataset())

    assert info.rows == 2000
    assert info.columns == 10
    assert info.features == list(DatasetRowChurn.model_fields)
    assert info.churn_distribution == {"0": 1597, "1": 403}
    assert sum(info.churn_distribution.values()) == info.rows


def test_build_dataset_info_for_empty_dataset_has_zero_classes() -> None:
    info = build_dataset_info([])

    assert info.rows == 0
    assert info.churn_distribution == {"0": 0, "1": 0}
