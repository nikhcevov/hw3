import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from hw3.preprocessing import CATEGORICAL_FEATURES, NUMERIC_FEATURES, prepare_data
from hw3.schemas import ModelMetrics

RANDOM_STATE = 42


def build_churn_pipeline() -> Pipeline:
    numeric = Pipeline(
        [
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    categorical = Pipeline(
        [
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore")),
        ]
    )
    preprocessor = ColumnTransformer(
        [
            ("numeric", numeric, NUMERIC_FEATURES),
            ("categorical", categorical, CATEGORICAL_FEATURES),
        ]
    )
    classifier = LogisticRegression(
        max_iter=1000,
        random_state=RANDOM_STATE,
        class_weight="balanced",
    )

    return Pipeline(
        [
            ("preprocessor", preprocessor),
            ("classifier", classifier),
        ]
    )


def train_churn_model(training_dataset: pd.DataFrame) -> Pipeline:
    split = prepare_data(training_dataset)
    pipeline = build_churn_pipeline()
    pipeline.fit(split.X_train, split.y_train)
    return pipeline


def evaluate_churn_model(pipeline: Pipeline, training_dataset: pd.DataFrame) -> ModelMetrics:
    split = prepare_data(training_dataset)
    predictions = pipeline.predict(split.X_test)

    return ModelMetrics(
        accuracy=float(accuracy_score(split.y_test, predictions)),
        f1=float(f1_score(split.y_test, predictions, pos_label=1)),
    )
