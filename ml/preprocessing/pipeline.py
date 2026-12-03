from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd


REQUIRED_COLUMNS = {
    "Project_ID",
    "Project_Name",
    "Sector",
    "State",
    "Original_Project_Cost",
    "Revised_Project_Cost",
    "Total_Expenditure",
    "Planned_Start_Date",
    "Planned_End_Date",
    "Snapshot_Date",
    "Planned_Progress",
    "Actual_Progress",
    "Milestones_Total",
    "Milestones_Completed",
    "Milestones_Delayed",
    "Implementation_Issues",
    "Cost_Overrun_Percentage",
    "Time_Overrun_Days",
    "Risk_Score",
}


@dataclass(frozen=True)
class ValidationReport:
    source_rows: int
    duplicate_rows: int
    invalid_rows_removed: int
    missing_values_after_cleaning: int
    outlier_rows_flagged: int
    clean_rows: int


def validate_schema(frame: pd.DataFrame) -> list[str]:
    return sorted(REQUIRED_COLUMNS.difference(frame.columns))


def clean_projects(frame: pd.DataFrame) -> tuple[pd.DataFrame, ValidationReport]:
    source_rows = len(frame)
    duplicate_count = int(frame.duplicated(subset=["Project_ID"]).sum())
    clean = frame.copy()
    clean = clean.drop_duplicates(subset=["Project_ID"], keep="first")
    rows_after_deduplication = len(clean)

    numeric_columns = [
        "Original_Project_Cost",
        "Revised_Project_Cost",
        "Total_Expenditure",
        "Planned_Progress",
        "Actual_Progress",
        "Milestones_Total",
        "Milestones_Completed",
        "Milestones_Delayed",
        "Implementation_Issues",
    ]
    for column in numeric_columns:
        clean[column] = pd.to_numeric(clean[column], errors="coerce")

    clean[numeric_columns] = clean[numeric_columns].apply(
        lambda series: series.fillna(series.median())
    )

    date_columns = [
        "Planned_Start_Date",
        "Planned_End_Date",
        "Snapshot_Date",
        "Actual_Start_Date",
        "Actual_End_Date",
    ]
    for column in date_columns:
        if column in clean:
            clean[column] = pd.to_datetime(clean[column], errors="coerce")

    if {"Planned_Start_Date", "Snapshot_Date"}.issubset(clean):
        clean = clean[
            clean["Snapshot_Date"].ge(clean["Planned_Start_Date"])
            & clean["Planned_Start_Date"].le(clean["Planned_End_Date"])
        ]

    clean = clean[
        clean["Original_Project_Cost"].gt(0)
        & clean["Revised_Project_Cost"].ge(0)
        & clean["Total_Expenditure"].ge(0)
        & clean["Planned_Progress"].between(0, 100)
        & clean["Actual_Progress"].between(0, 100)
    ]

    cost_cap = clean["Original_Project_Cost"].quantile(0.995)
    outliers = (clean["Original_Project_Cost"] > cost_cap).sum()

    clean["Cost_to_Date_Ratio"] = (
        clean["Total_Expenditure"] / clean["Revised_Project_Cost"].clip(lower=1)
    )
    clean["Budget_Deviation"] = (
        clean["Revised_Project_Cost"] - clean["Original_Project_Cost"]
    ) / clean["Original_Project_Cost"].clip(lower=1)
    clean["Schedule_Slippage"] = np.clip(
        clean["Planned_Progress"] - clean["Actual_Progress"], 0, 100
    ) / 100
    clean["Milestone_Delay_Ratio"] = (
        clean["Milestones_Delayed"]
        / clean["Milestones_Total"].clip(lower=1)
    )
    clean["Expenditure_Risk"] = np.clip(clean["Cost_to_Date_Ratio"] - clean["Actual_Progress"] / 100, -1, 1)

    missing_count = int(clean.isna().sum().sum())
    return clean, ValidationReport(
        source_rows=source_rows,
        duplicate_rows=duplicate_count,
        invalid_rows_removed=rows_after_deduplication - len(clean),
        missing_values_after_cleaning=missing_count,
        outlier_rows_flagged=int(outliers),
        clean_rows=len(clean),
    )


def point_in_time_features(frame: pd.DataFrame) -> pd.DataFrame:
    required = [
        "Cost_to_Date_Ratio",
        "Budget_Deviation",
        "Schedule_Slippage",
        "Milestone_Delay_Ratio",
        "Expenditure_Risk",
        "Implementation_Issues",
        "Milestones_Delayed",
    ]
    feature_columns = [column for column in required if column in frame]
    result = frame[feature_columns].copy()
    for column in result:
        result[column] = pd.to_numeric(result[column], errors="coerce").fillna(0)
    return result


def run_pipeline(source: Path, output: Path) -> tuple[pd.DataFrame, ValidationReport]:
    frame = pd.read_csv(source)
    missing_columns = validate_schema(frame)
    if missing_columns:
        raise ValueError(f"Missing required columns: {', '.join(missing_columns)}")
    clean, report = clean_projects(frame)
    output.parent.mkdir(parents=True, exist_ok=True)
    clean.to_csv(output, index=False)
    return clean, report
