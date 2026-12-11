import pandas as pd
from sklearn.pipeline import Pipeline

from hw3.schemas import FeatureVectorChurn, PredictionResponseChurn


def predict_churn(
    pipeline: Pipeline, vectors: list[FeatureVectorChurn]
) -> list[PredictionResponseChurn]:
    if not vectors:
        return []

    frame = pd.DataFrame([vector.model_dump() for vector in vectors])
    labels = pipeline.predict(frame)
    probabilities = pipeline.predict_proba(frame)
    classes = [int(class_label) for class_label in pipeline.classes_]

    return [
        PredictionResponseChurn(
            churn=int(label),
            probabilities={
                str(class_label): float(probability)
                for class_label, probability in zip(classes, row, strict=True)
            },
        )
        for label, row in zip(labels, probabilities, strict=True)
    ]
