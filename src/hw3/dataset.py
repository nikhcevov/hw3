from collections import Counter
from csv import DictReader
from pathlib import Path

import pandas as pd

from hw3.schemas import DatasetInfo, DatasetRowChurn

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATASET_PATH = PROJECT_ROOT / "data" / "churn_dataset.csv"


def load_dataset(path: Path | str = DEFAULT_DATASET_PATH) -> list[DatasetRowChurn]:
    with Path(path).open(newline="", encoding="utf-8") as file:
        return [DatasetRowChurn.model_validate(row) for row in DictReader(file)]


def load_dataframe(path: Path | str = DEFAULT_DATASET_PATH) -> pd.DataFrame:
    return pd.read_csv(path)


def build_dataset_info(rows: list[DatasetRowChurn]) -> DatasetInfo:
    distribution = Counter(str(row.churn) for row in rows)
    distribution.setdefault("0", 0)
    distribution.setdefault("1", 0)

    return DatasetInfo(
        rows=len(rows),
        columns=len(DatasetRowChurn.model_fields),
        features=list(DatasetRowChurn.model_fields),
        churn_distribution=dict(sorted(distribution.items())),
    )
