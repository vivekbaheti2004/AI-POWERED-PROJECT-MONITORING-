from __future__ import annotations

import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import shap
from sklearn.ensemble import (
    GradientBoostingClassifier,
    GradientBoostingRegressor,
    RandomForestClassifier,
    RandomForestRegressor,
)
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import (
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    precision_score,
    recall_score,
    roc_auc_score,
    root_mean_squared_error,
    r2_score,
)
from sklearn.model_selection import KFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier, XGBRegressor


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "ml" / "preprocessing"))
from pipeline import point_in_time_features

DATA = ROOT / "data" / "processed" / "projects_processed.csv"
OUTPUT = ROOT / "ml" / "saved_models"


def regression_metrics(y_true, y_pred) -> dict:
    return {
        "MAE": float(mean_absolute_error(y_true, y_pred)),
        "RMSE": float(root_mean_squared_error(y_true, y_pred)),
        "R2": float(r2_score(y_true, y_pred)),
    }


def train_cost_model(frame: pd.DataFrame) -> tuple[dict, object]:
    features = point_in_time_features(frame)
    target = frame["Cost_Overrun_Percentage"]
    train_x, test_x, train_y, test_y = train_test_split(
        features, target, test_size=0.2, random_state=26103
    )
    candidates = {
        "linear_regression": LinearRegression(),
        "random_forest": RandomForestRegressor(n_estimators=200, random_state=26103, n_jobs=-1),
        "gradient_boosting": GradientBoostingRegressor(random_state=26103),
        "xgboost": XGBRegressor(random_state=26103, n_estimators=200, max_depth=4),
    }
    results = {}
    fitted = {}
    for name, model in candidates.items():
        model.fit(train_x, train_y)
        predictions = model.predict(test_x)
        results[name] = regression_metrics(test_y, predictions)
        fitted[name] = model
    best_name = min(results, key=lambda name: results[name]["MAE"])
    return results, fitted[best_name]


def train_delay_model(frame: pd.DataFrame) -> tuple[dict, object]:
    features = point_in_time_features(frame)
    target = frame["Time_Overrun_Days"]
    train_x, test_x, train_y, test_y = train_test_split(
        features, target, test_size=0.2, random_state=26103
    )
    candidates = {
        "linear_regression": LinearRegression(),
        "random_forest": RandomForestRegressor(n_estimators=200, random_state=26103, n_jobs=-1),
        "gradient_boosting": GradientBoostingRegressor(random_state=26103),
        "xgboost": XGBRegressor(random_state=26103, n_estimators=200, max_depth=4),
    }
    results = {}
    fitted = {}
    for name, model in candidates.items():
        model.fit(train_x, train_y)
        predictions = model.predict(test_x)
        results[name] = regression_metrics(test_y, predictions)
        fitted[name] = model
    best_name = min(results, key=lambda name: results[name]["MAE"])
    return results, fitted[best_name]


def train_risk_model(frame: pd.DataFrame) -> tuple[dict, object]:
    features = point_in_time_features(frame)
    target = frame["Risk_Score"]
    train_x, test_x, train_y, test_y = train_test_split(
        features, target, test_size=0.2, random_state=26103, stratify=None
    )
    labels = pd.cut(
        train_y,
        bins=[-np.inf, 34, 54, 74, np.inf],
        labels=[0, 1, 2, 3],
    ).astype(int)
    test_labels = pd.cut(
        test_y,
        bins=[-np.inf, 34, 54, 74, np.inf],
        labels=[0, 1, 2, 3],
    ).astype(int)

    candidates = {
        "logistic_regression": Pipeline(
            [
                ("scale", StandardScaler()),
                ("model", LogisticRegression(max_iter=1000, random_state=26103)),
            ]
        ),
        "random_forest": RandomForestClassifier(n_estimators=200, random_state=26103, n_jobs=-1),
        "gradient_boosting": GradientBoostingClassifier(random_state=26103),
        "xgboost": XGBClassifier(random_state=26103, n_estimators=200, max_depth=4),
    }
    results = {}
    fitted = {}
    for name, model in candidates.items():
        model.fit(train_x, labels)
        predictions = model.predict(test_x)
        probabilities = model.predict_proba(test_x)
        report = {
            "precision_macro": float(precision_score(test_labels, predictions, average="macro", zero_division=0)),
            "recall_macro": float(recall_score(test_labels, predictions, average="macro", zero_division=0)),
            "f1_macro": float(f1_score(test_labels, predictions, average="macro", zero_division=0)),
        }
        try:
            report["roc_auc_ovr"] = float(
                roc_auc_score(test_labels, probabilities, multi_class="ovr")
            )
        except ValueError:
            report["roc_auc_ovr"] = None
        report["confusion_matrix"] = confusion_matrix(test_labels, predictions).tolist()
        results[name] = report
        fitted[name] = model
    best_name = max(results, key=lambda name: results[name]["f1_macro"])
    return results, fitted[best_name]


def main() -> None:
    frame = pd.read_csv(DATA)
    cost_results, cost_model = train_cost_model(frame)
    delay_results, delay_model = train_delay_model(frame)
    risk_results, risk_model = train_risk_model(frame)

    OUTPUT.mkdir(parents=True, exist_ok=True)
    joblib.dump(cost_model, OUTPUT / "cost_overrun_model.joblib")
    joblib.dump(delay_model, OUTPUT / "delay_model.joblib")
    joblib.dump(risk_model, OUTPUT / "risk_classifier.joblib")
    joblib.dump(point_in_time_features(frame).columns.tolist(), OUTPUT / "feature_columns.joblib")

    report = {
        "dataset": str(DATA),
        "synthetic": True,
        "target_isolation": [
            "Cost_Overrun_Percentage",
            "Time_Overrun_Days",
            "Risk_Score",
        ],
        "cost_overrun": cost_results,
        "time_overrun": delay_results,
        "risk_classification": risk_results,
        "note": "Metrics are from one held-out split of a labeled synthetic demonstration dataset.",
    }
    (OUTPUT / "evaluation_metrics.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
