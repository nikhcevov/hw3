import pytest
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from hw3.dataset import load_dataframe
from hw3.preprocessing import prepare_data
from hw3.training import build_churn_pipeline, evaluate_churn_model, train_churn_model


def test_pipeline_combines_preprocessing_and_classifier() -> None:
    pipeline = build_churn_pipeline()

    assert isinstance(pipeline, Pipeline)
    preprocessor = pipeline.named_steps["preprocessor"]
    assert isinstance(preprocessor, ColumnTransformer)

    transformers = {name: transformer for name, transformer, _ in preprocessor.transformers}
    numeric = transformers["numeric"]
    categorical = transformers["categorical"]

    assert isinstance(numeric, Pipeline)
    assert isinstance(numeric.named_steps["imputer"], SimpleImputer)
    assert isinstance(numeric.named_steps["scaler"], StandardScaler)

    assert isinstance(categorical, Pipeline)
    assert isinstance(categorical.named_steps["imputer"], SimpleImputer)
    assert isinstance(categorical.named_steps["onehot"], OneHotEncoder)

    classifier = pipeline.named_steps["classifier"]
    assert isinstance(classifier, LogisticRegression)
    assert classifier.class_weight == "balanced"


def test_train_churn_model_returns_fitted_pipeline() -> None:
    frame = load_dataframe()

    pipeline = train_churn_model(frame)
    split = prepare_data(frame)
    predictions = pipeline.predict(split.X_test)

    assert isinstance(pipeline, Pipeline)
    assert len(predictions) == 400
    assert set(predictions) <= {0, 1}
    assert set(pipeline.named_steps["classifier"].classes_) == {0, 1}


def test_unseen_category_does_not_break_prediction() -> None:
    frame = load_dataframe()
    split = prepare_data(frame)
    pipeline = build_churn_pipeline()
    pipeline.fit(split.X_train, split.y_train)

    changed = split.X_test.copy()
    changed.loc[changed.index[0], "region"] = "mars"

    predictions = pipeline.predict(changed)

    assert len(predictions) == len(changed)


def test_evaluate_churn_model_matches_sklearn_scores() -> None:
    frame = load_dataframe()
    pipeline = train_churn_model(frame)

    metrics = evaluate_churn_model(pipeline, frame)

    split = prepare_data(frame)
    predictions = pipeline.predict(split.X_test)
    assert metrics.accuracy == pytest.approx(accuracy_score(split.y_test, predictions))
    assert metrics.f1 == pytest.approx(f1_score(split.y_test, predictions, pos_label=1))
    assert metrics.accuracy > 0.5
    assert metrics.f1 > 0.3
