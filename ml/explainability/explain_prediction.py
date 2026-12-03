from __future__ import annotations

from pathlib import Path
from typing import Iterable

import joblib
import numpy as np
import pandas as pd
import shap


ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / "ml" / "saved_models"


def explain_risk_prediction(features: pd.DataFrame, row_index: int = 0) -> dict:
    model = joblib.load(MODELS / "risk_classifier.joblib")
    feature_names = joblib.load(MODELS / "feature_columns.joblib")
    values = features[feature_names]

    predicted_class = int(model.predict(values.iloc[[row_index]])[0])
    explainer = shap.Explainer(model.predict_proba, values)
    explanation = explainer(values.iloc[[row_index]])
    contributions = np.asarray(explanation.values)[0]
    if contributions.ndim == 2:
        class_values = contributions[:, predicted_class]
    else:
        class_values = contributions

    ranked = sorted(
        (
            {
                "feature": feature,
                "contribution": float(contribution),
                "direction": "increases risk" if contribution > 0 else "decreases risk",
            }
            for feature, contribution in zip(feature_names, class_values)
        ),
        key=lambda item: abs(item["contribution"]),
        reverse=True,
    )

    labels = ["Low", "Moderate", "High", "Critical"]
    return {
        "predicted_risk_level": labels[predicted_class],
        "main_factors": ranked[:5],
        "disclaimer": "SHAP values explain this synthetic model output; they are not verified causes.",
    }
