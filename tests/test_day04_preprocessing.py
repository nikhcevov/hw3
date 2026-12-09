import numpy as np
import pandas as pd

from hw3.dataset import load_dataframe
from hw3.preprocessing import (
    CATEGORICAL_FEATURES,
    NUMERIC_FEATURES,
    TARGET,
    impute_missing,
    prepare_data,
    summarize_split,
)

EXPECTED_COLUMNS = [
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

FEATURE_COLUMNS = [*NUMERIC_FEATURES, *CATEGORICAL_FEATURES]


def test_load_dataframe_reads_full_dataset() -> None:
    frame = load_dataframe()

    assert frame.shape == (2000, 10)
    assert list(frame.columns) == EXPECTED_COLUMNS
    assert str(frame["monthly_fee"].dtype) == "float64"
    assert str(frame["support_requests"].dtype) == "int64"


def test_feature_lists_match_spec() -> None:
    assert NUMERIC_FEATURES == [
        "monthly_fee",
        "usage_hours",
        "support_requests",
        "account_age_months",
        "failed_payments",
        "autopay_enabled",
    ]
    assert CATEGORICAL_FEATURES == ["region", "device_type", "payment_method"]
    assert TARGET == "churn"
    assert set(NUMERIC_FEATURES).isdisjoint(CATEGORICAL_FEATURES)
    assert set(FEATURE_COLUMNS) == set(EXPECTED_COLUMNS) - {TARGET}


def test_prepare_data_separates_x_and_y() -> None:
    split = prepare_data(load_dataframe())

    assert list(split.X_train.columns) == FEATURE_COLUMNS
    assert list(split.X_test.columns) == FEATURE_COLUMNS
    assert split.y_train.name == TARGET
    assert split.y_test.name == TARGET
    assert len(split.X_train) == len(split.y_train) == 1600
    assert len(split.X_test) == len(split.y_test) == 400


def test_split_is_deterministic_and_stratified() -> None:
    frame = load_dataframe()
    first = prepare_data(frame)
    second = prepare_data(frame)

    pd.testing.assert_frame_equal(first.X_train, second.X_train)
    pd.testing.assert_frame_equal(first.X_test, second.X_test)
    pd.testing.assert_series_equal(first.y_train, second.y_train)
    pd.testing.assert_series_equal(first.y_test, second.y_test)

    full_share = frame[TARGET].mean()
    for target in (first.y_train, first.y_test):
        assert set(target.unique()) == {0, 1}
        assert abs(target.mean() - full_share) < 0.01


def test_impute_missing_uses_train_statistics() -> None:
    source = load_dataframe().iloc[[0, 1]].copy()
    source.loc[0, "monthly_fee"] = np.nan
    source.loc[0, "region"] = np.nan

    train = source.iloc[[1]]
    test = source.iloc[[0]]
    train_ready, test_ready = impute_missing(train, test)

    assert test_ready.loc[0, "monthly_fee"] == train.loc[1, "monthly_fee"]
    assert test_ready.loc[0, "region"] == train.loc[1, "region"]
    assert not train_ready.isna().any().any()
    assert not test_ready.isna().any().any()


def test_prepare_data_handles_missing_features() -> None:
    frame = load_dataframe().copy()
    frame.loc[0, "monthly_fee"] = np.nan
    frame.loc[1, "region"] = np.nan

    split = prepare_data(frame)

    assert not split.X_train.isna().any().any()
    assert not split.X_test.isna().any().any()


def test_prepare_data_drops_rows_without_target() -> None:
    frame = load_dataframe().copy()
    frame.loc[0, TARGET] = np.nan

    split = prepare_data(frame)

    assert len(split.X_train) + len(split.X_test) == 1999


def test_summarize_split_reports_sizes_and_distributions() -> None:
    split = prepare_data(load_dataframe())

    info = summarize_split(split)

    assert info.train.rows == 1600
    assert info.test.rows == 400
    assert info.train.churn_distribution == {"0": 1278, "1": 322}
    assert info.test.churn_distribution == {"0": 319, "1": 81}
    assert sum(info.train.churn_distribution.values()) == info.train.rows
    assert sum(info.test.churn_distribution.values()) == info.test.rows
