from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import joblib
import pytest
from sklearn.pipeline import Pipeline

from hw3.dataset import load_dataframe
from hw3.model_registry import (
    clear_current_model,
    get_current_model,
    load_model_into_registry,
    set_current_model,
)
from hw3.model_store import (
    DEFAULT_MODEL_PATH,
    ModelArtifact,
    load_churn_model,
    save_churn_model,
)
from hw3.preprocessing import prepare_data
from hw3.training import evaluate_churn_model, train_churn_model


@pytest.fixture(autouse=True)
def reset_registry() -> Iterator[None]:
    clear_current_model()
    yield
    clear_current_model()


@pytest.fixture
def artifact() -> ModelArtifact:
    frame = load_dataframe()
    pipeline = train_churn_model(frame)
    return ModelArtifact(
        pipeline=pipeline,
        metrics=evaluate_churn_model(pipeline, frame),
        trained_at=datetime(2026, 12, 11, 12, 0, tzinfo=UTC),
    )


def test_default_model_path_points_to_models_directory() -> None:
    expected = Path(__file__).parents[1] / "models" / "churn_model.joblib"

    assert expected == DEFAULT_MODEL_PATH


def test_save_and_load_round_trip(artifact: ModelArtifact, tmp_path: Path) -> None:
    path = tmp_path / "nested" / "churn_model.joblib"

    saved = save_churn_model(artifact, path)
    loaded = load_churn_model(path)

    assert saved == path
    assert path.is_file()
    assert isinstance(loaded.pipeline, Pipeline)
    assert loaded.metrics == artifact.metrics
    assert loaded.trained_at == artifact.trained_at

    split = prepare_data(load_dataframe())
    original = artifact.pipeline.predict(split.X_test)
    restored = loaded.pipeline.predict(split.X_test)
    assert (original == restored).all()


def test_load_missing_model_raises(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        load_churn_model(tmp_path / "missing.joblib")


def test_load_rejects_wrong_artifact(tmp_path: Path) -> None:
    path = tmp_path / "wrong.joblib"
    joblib.dump({"not": "a model"}, path)

    with pytest.raises(ValueError, match="Unexpected model artifact"):
        load_churn_model(path)


def test_registry_set_get_clear(artifact: ModelArtifact) -> None:
    assert get_current_model() is None

    set_current_model(artifact)
    assert get_current_model() is artifact

    clear_current_model()
    assert get_current_model() is None


def test_registry_loads_valid_model(artifact: ModelArtifact, tmp_path: Path) -> None:
    path = tmp_path / "churn_model.joblib"
    save_churn_model(artifact, path)
    clear_current_model()

    loaded = load_model_into_registry(path)

    assert loaded is not None
    assert get_current_model() is loaded
    assert loaded.metrics == artifact.metrics


def test_registry_ignores_missing_model(tmp_path: Path) -> None:
    assert load_model_into_registry(tmp_path / "missing.joblib") is None
    assert get_current_model() is None


def test_registry_ignores_corrupt_model(tmp_path: Path) -> None:
    path = tmp_path / "corrupt.joblib"
    path.write_text("not a joblib file", encoding="utf-8")

    assert load_model_into_registry(path) is None
    assert get_current_model() is None
