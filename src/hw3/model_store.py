from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import joblib
from sklearn.pipeline import Pipeline

from hw3.schemas import ModelMetrics

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MODEL_PATH = PROJECT_ROOT / "models" / "churn_model.joblib"


@dataclass(frozen=True)
class ModelArtifact:
    pipeline: Pipeline
    metrics: ModelMetrics
    trained_at: datetime


def save_churn_model(artifact: ModelArtifact, path: Path | str | None = None) -> Path:
    target = Path(path) if path is not None else DEFAULT_MODEL_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(artifact, target)
    return target


def load_churn_model(path: Path | str | None = None) -> ModelArtifact:
    target = Path(path) if path is not None else DEFAULT_MODEL_PATH
    loaded = joblib.load(target)
    if not isinstance(loaded, ModelArtifact):
        raise ValueError(f"Unexpected model artifact: {type(loaded).__name__}")
    return loaded
