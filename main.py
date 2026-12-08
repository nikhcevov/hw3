from fastapi import FastAPI, Query

from hw3.dataset import build_dataset_info, load_dataset
from hw3.schemas import DatasetInfo, DatasetRowChurn, FeatureVectorChurn

app = FastAPI()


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
