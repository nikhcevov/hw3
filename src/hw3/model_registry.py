import logging
from pathlib import Path

from hw3.model_store import ModelArtifact, load_churn_model

logger = logging.getLogger(__name__)

_current_model: ModelArtifact | None = None


def get_current_model() -> ModelArtifact | None:
    return _current_model


def set_current_model(artifact: ModelArtifact) -> None:
    global _current_model
    _current_model = artifact


def clear_current_model() -> None:
    global _current_model
    _current_model = None


def load_model_into_registry(path: Path | str | None = None) -> ModelArtifact | None:
    try:
        artifact = load_churn_model(path)
    except FileNotFoundError:
        logger.info("No saved churn model found at startup")
        clear_current_model()
        return None
    except Exception:
        logger.warning("Failed to load churn model at startup", exc_info=True)
        clear_current_model()
        return None

    set_current_model(artifact)
    return artifact
