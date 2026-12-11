from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from datetime import UTC, datetime

from fastapi import FastAPI, HTTPException, Query

from hw3.dataset import build_dataset_info, load_dataframe, load_dataset
from hw3.model_registry import get_current_model, load_model_into_registry, set_current_model
from hw3.model_store import ModelArtifact, save_churn_model
from hw3.preprocessing import prepare_data, summarize_split
from hw3.schemas import (
    DatasetInfo,
    DatasetRowChurn,
    DatasetSplitInfo,
    FeatureVectorChurn,
    ModelMetrics,
    ModelStatus,
)
from hw3.training import evaluate_churn_model, train_churn_model


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None]:
    load_model_into_registry()
    yield


app = FastAPI(lifespan=lifespan)


@app.get("/")
def read_root() -> dict[str, str]:
    return {"message": "ml churn service is running"}


@app.post("/predict")
def predict(payload: FeatureVectorChurn) -> FeatureVectorChurn:
    return payload


@app.get("/dataset/preview")
def preview_dataset(n: int = Query(default=5, ge=1)) -> list[DatasetRowChurn]:
    return load_dataset()[:n]


@app.get("/dataset/info")
def read_dataset_info() -> DatasetInfo:
    return build_dataset_info(load_dataset())


@app.get("/dataset/split-info")
def read_split_info() -> DatasetSplitInfo:
    return summarize_split(prepare_data(load_dataframe()))


@app.post("/model/train")
def train_model() -> ModelMetrics:
    try:
        frame = load_dataframe()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Dataset not found") from exc

    if frame.empty:
        raise HTTPException(status_code=400, detail="Dataset is empty")

    try:
        pipeline = train_churn_model(frame)
        metrics = evaluate_churn_model(pipeline, frame)
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=f"Dataset cannot be used for training: {exc}",
        ) from exc

    artifact = ModelArtifact(
        pipeline=pipeline,
        metrics=metrics,
        trained_at=datetime.now(UTC),
    )
    save_churn_model(artifact)
    set_current_model(artifact)
    return metrics


@app.get("/model/status")
def read_model_status() -> ModelStatus:
    artifact = get_current_model()
    if artifact is None:
        return ModelStatus(trained=False, trained_at=None, metrics=None)

    return ModelStatus(
        trained=True,
        trained_at=artifact.trained_at,
        metrics=artifact.metrics,
    )
