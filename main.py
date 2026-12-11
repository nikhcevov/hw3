from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from typing import Annotated

from fastapi import Body, FastAPI, HTTPException, Query

from hw3.dataset import build_dataset_info, load_dataframe, load_dataset
from hw3.model_registry import get_current_model, load_model_into_registry, set_current_model
from hw3.model_store import ModelArtifact, save_churn_model
from hw3.prediction import predict_churn
from hw3.preprocessing import prepare_data, summarize_split
from hw3.schemas import (
    DatasetInfo,
    DatasetRowChurn,
    DatasetSplitInfo,
    FeatureVectorChurn,
    ModelMetrics,
    ModelStatus,
    PredictionResponseChurn,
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


@app.post(
    "/predict",
    summary="Predict customer churn",
    description=(
        "Accepts one FeatureVectorChurn or a list of them. Returns the predicted "
        "churn class and class probabilities for each input."
    ),
    responses={
        200: {
            "description": "Prediction for one client or a batch",
            "content": {
                "application/json": {
                    "examples": {
                        "single": {
                            "summary": "Single client",
                            "value": {
                                "churn": 0,
                                "probabilities": {"0": 0.536, "1": 0.464},
                            },
                        },
                        "batch": {
                            "summary": "Batch of two clients",
                            "value": [
                                {
                                    "churn": 0,
                                    "probabilities": {"0": 0.862, "1": 0.138},
                                },
                                {
                                    "churn": 1,
                                    "probabilities": {"0": 0.061, "1": 0.939},
                                },
                            ],
                        },
                    }
                }
            },
        },
        503: {
            "description": "Model is not trained",
            "content": {
                "application/json": {
                    "example": {"detail": "Model is not trained. Call POST /model/train first."}
                }
            },
        },
    },
)
def predict(
    payload: Annotated[
        FeatureVectorChurn | list[FeatureVectorChurn],
        Body(
            openapi_examples={
                "single": {
                    "summary": "Single client",
                    "value": {
                        "monthly_fee": 19.99,
                        "usage_hours": 21.48,
                        "support_requests": 2,
                        "account_age_months": 1,
                        "failed_payments": 0,
                        "region": "america",
                        "device_type": "mobile",
                        "payment_method": "card",
                        "autopay_enabled": 1,
                    },
                },
                "batch": {
                    "summary": "Batch of two clients",
                    "value": [
                        {
                            "monthly_fee": 9.99,
                            "usage_hours": 30.0,
                            "support_requests": 0,
                            "account_age_months": 36,
                            "failed_payments": 0,
                            "region": "europe",
                            "device_type": "desktop",
                            "payment_method": "card",
                            "autopay_enabled": 1,
                        },
                        {
                            "monthly_fee": 29.99,
                            "usage_hours": 2.0,
                            "support_requests": 8,
                            "account_age_months": 2,
                            "failed_payments": 3,
                            "region": "africa",
                            "device_type": "mobile",
                            "payment_method": "crypto",
                            "autopay_enabled": 0,
                        },
                    ],
                },
            }
        ),
    ],
) -> PredictionResponseChurn | list[PredictionResponseChurn]:
    artifact = get_current_model()
    if artifact is None:
        raise HTTPException(
            status_code=503,
            detail="Model is not trained. Call POST /model/train first.",
        )

    is_batch = isinstance(payload, list)
    vectors = payload if is_batch else [payload]
    predictions = predict_churn(artifact.pipeline, vectors)
    return predictions if is_batch else predictions[0]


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
