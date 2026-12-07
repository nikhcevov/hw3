import csv
from pathlib import Path

from hw3 import __version__

DATASET = Path(__file__).parents[1] / "data" / "churn_dataset.csv"

EXPECTED_COLUMNS = {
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
}


def test_package_imports() -> None:
    assert __version__ == "0.1.0"


def test_dataset_has_expected_columns() -> None:
    with DATASET.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        rows = list(reader)

    assert set(reader.fieldnames or []) == EXPECTED_COLUMNS
    assert len(rows) == 2000
