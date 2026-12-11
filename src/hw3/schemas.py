from datetime import datetime

from pydantic import BaseModel, Field


class FeatureVectorChurn(BaseModel):
    monthly_fee: float
    usage_hours: float
    support_requests: int
    account_age_months: int
    failed_payments: int
    region: str
    device_type: str
    payment_method: str
    autopay_enabled: int


class DatasetRowChurn(FeatureVectorChurn):
    churn: int


class DatasetInfo(BaseModel):
    rows: int
    columns: int
    features: list[str]
    churn_distribution: dict[str, int]


class SplitPart(BaseModel):
    rows: int
    churn_distribution: dict[str, int]


class DatasetSplitInfo(BaseModel):
    train: SplitPart
    test: SplitPart


class ModelMetrics(BaseModel):
    accuracy: float
    f1: float


class ModelStatus(BaseModel):
    trained: bool
    trained_at: datetime | None
    metrics: ModelMetrics | None


class PredictionResponseChurn(BaseModel):
    churn: int = Field(
        description="Predicted churn class: 1 means the customer left, 0 means stayed."
    )
    probabilities: dict[str, float] = Field(
        description='Class probabilities keyed by string label ("0" or "1").'
    )
