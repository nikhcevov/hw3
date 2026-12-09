from collections import Counter
from dataclasses import dataclass

import pandas as pd
from sklearn.model_selection import train_test_split

from hw3.schemas import DatasetSplitInfo, SplitPart

NUMERIC_FEATURES = [
    "monthly_fee",
    "usage_hours",
    "support_requests",
    "account_age_months",
    "failed_payments",
    "autopay_enabled",
]
CATEGORICAL_FEATURES = ["region", "device_type", "payment_method"]
TARGET = "churn"

TEST_SIZE = 0.2
RANDOM_STATE = 42


@dataclass(frozen=True)
class DatasetSplit:
    X_train: pd.DataFrame
    X_test: pd.DataFrame
    y_train: pd.Series
    y_test: pd.Series


def split_features(frame: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    return frame[[*NUMERIC_FEATURES, *CATEGORICAL_FEATURES]], frame[TARGET]


def impute_missing(
    X_train: pd.DataFrame, X_test: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame]:
    numeric_fill = X_train[NUMERIC_FEATURES].median().fillna(0.0)
    modes = X_train[CATEGORICAL_FEATURES].mode()
    categorical_fill = (
        modes.iloc[0] if not modes.empty else pd.Series("unknown", index=CATEGORICAL_FEATURES)
    )
    fill_values: dict[str, float | str] = {
        **numeric_fill.to_dict(),
        **categorical_fill.to_dict(),
    }

    return X_train.fillna(fill_values), X_test.fillna(fill_values)


def split_train_test(
    X: pd.DataFrame,
    y: pd.Series,
    *,
    test_size: float = TEST_SIZE,
    random_state: int = RANDOM_STATE,
) -> DatasetSplit:
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=test_size,
        random_state=random_state,
        stratify=y,
    )
    return DatasetSplit(X_train, X_test, y_train, y_test)


def prepare_data(
    frame: pd.DataFrame,
    *,
    test_size: float = TEST_SIZE,
    random_state: int = RANDOM_STATE,
) -> DatasetSplit:
    labeled = frame.dropna(subset=[TARGET])
    X, y = split_features(labeled)
    split = split_train_test(
        X,
        y,
        test_size=test_size,
        random_state=random_state,
    )
    X_train, X_test = impute_missing(split.X_train, split.X_test)
    return DatasetSplit(X_train, X_test, split.y_train, split.y_test)


def _churn_distribution(values: pd.Series) -> dict[str, int]:
    distribution = Counter(str(int(value)) for value in values)
    distribution.setdefault("0", 0)
    distribution.setdefault("1", 0)
    return dict(sorted(distribution.items()))


def summarize_split(split: DatasetSplit) -> DatasetSplitInfo:
    return DatasetSplitInfo(
        train=SplitPart(
            rows=len(split.y_train),
            churn_distribution=_churn_distribution(split.y_train),
        ),
        test=SplitPart(
            rows=len(split.y_test),
            churn_distribution=_churn_distribution(split.y_test),
        ),
    )
