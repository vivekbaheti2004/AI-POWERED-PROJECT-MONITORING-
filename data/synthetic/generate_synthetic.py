from __future__ import annotations

import argparse
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd


SECTORS = ["Roads", "Railways", "Water", "Power", "Urban Infrastructure", "Health", "Education"]
STATES = ["Maharashtra", "Karnataka", "Tamil Nadu", "Gujarat", "Odisha", "Rajasthan", "Kerala"]
LAND_STATUS = ["Completed", "In Progress", "Not Started", "Delayed"]
CONTRACTOR_PERFORMANCE = ["Poor", "Below Average", "Average", "Good", "Excellent"]
PROJECT_STATUS = ["On Track", "Delayed", "At Risk", "Completed", "On Hold"]
PROJECT_NAME_TEMPLATES = {
    "Roads": [
        "Highway Corridor Upgrade",
        "Rural Road Connectivity",
        "Bridge Rehabilitation",
        "Urban Arterial Improvement",
        "Road Safety Improvements",
    ],
    "Railways": [
        "Rail Corridor Modernization",
        "Station Accessibility Upgrade",
        "Track Electrification",
        "Railway Bridge Renewal",
        "Freight Terminal Development",
    ],
    "Water": [
        "Regional Water Supply Network",
        "Rural Pipeline Expansion",
        "Reservoir Rehabilitation",
        "Wastewater Treatment Upgrade",
        "Irrigation Canal Improvement",
    ],
    "Power": [
        "Grid Modernization",
        "Renewable Energy Connection",
        "Substation Capacity Upgrade",
        "Rural Electrification",
        "Transmission Line Expansion",
    ],
    "Urban Infrastructure": [
        "Urban Mobility Improvement",
        "Stormwater Drainage Upgrade",
        "Municipal Services Renewal",
        "Public Transport Expansion",
        "Smart Streetlighting",
    ],
    "Health": [
        "District Hospital Expansion",
        "Community Health Centre Upgrade",
        "Medical Equipment Modernization",
        "Rural Health Facility Development",
        "Emergency Care Improvement",
    ],
    "Education": [
        "School Facilities Modernization",
        "Rural Classroom Expansion",
        "Technical Training Centre",
        "Campus Accessibility Upgrade",
        "Digital Learning Infrastructure",
    ],
}


def generate_synthetic_projects(rows: int, seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    planned_duration = rng.integers(18, 96, rows)
    planned_start = pd.Timestamp("2020-01-01") + pd.to_timedelta(
        rng.integers(0, 1800, rows), unit="D"
    )
    planned_end = planned_start + pd.to_timedelta(planned_duration * 30, unit="D")
    actual_start = planned_start + pd.to_timedelta(rng.integers(0, 180, rows), unit="D")
    month_offset = rng.integers(0, planned_duration + 1, rows)
    snapshot_date = planned_start + pd.to_timedelta(month_offset * 30, unit="D")

    original_cost = rng.integers(5, 2500, rows) * 10_000
    revised_cost = original_cost * rng.uniform(0.98, 1.35, rows)
    progress_ratio = np.clip(rng.beta(5, 2, rows), 0, 1)
    planned_progress = np.clip(progress_ratio + rng.normal(0.08, 0.08, rows), 0.05, 1)
    actual_progress = np.clip(progress_ratio - rng.normal(0.12, 0.12, rows), 0, 1)
    expenditure_ratio = np.clip(
        progress_ratio * rng.uniform(0.75, 1.35, rows) + rng.normal(0.03, 0.08, rows),
        0,
        1.45,
    )
    total_expenditure = revised_cost * expenditure_ratio

    milestones_total = rng.integers(3, 16, rows)
    milestone_completion = np.clip(actual_progress * milestones_total, 0, milestones_total)
    milestones_completed = np.floor(milestone_completion).astype(int)
    milestones_delayed = rng.integers(0, 5, rows)
    implementation_issues = rng.integers(0, 8, rows)
    schedule_slippage = np.clip(planned_progress - actual_progress, 0, 1)
    budget_deviation = np.maximum(total_expenditure - original_cost, 0) / original_cost

    cost_overrun_pct = np.maximum((revised_cost - original_cost) / original_cost, 0)
    cost_overrun_pct += rng.uniform(0, 0.12, rows) * (
        budget_deviation > 0.08
    )
    time_overrun_days = np.maximum(
        rng.normal(0, 180, rows)
        + schedule_slippage * 240
        + milestones_delayed * 18
        + implementation_issues * 12,
        0,
    ).round()

    risk_score = (
        30 * np.clip(budget_deviation / 0.25, 0, 1)
        + 30 * np.clip(schedule_slippage / 0.35, 0, 1)
        + 20 * np.clip(milestones_delayed / 5, 0, 1)
        + 20 * np.clip(implementation_issues / 8, 0, 1)
    )
    risk_score = np.clip(risk_score + rng.normal(0, 3, rows), 0, 100).round(1)
    risk_level = np.where(
        risk_score >= 75,
        "Critical",
        np.where(risk_score >= 55, "High", np.where(risk_score >= 35, "Moderate", "Low")),
    )
    sectors = rng.choice(SECTORS, rows)
    states = rng.choice(STATES, rows)

    data = pd.DataFrame(
        {
            "Project_ID": [f"SYN-{i:05d}" for i in range(1, rows + 1)],
            "Project_Name": [
                f"Synthetic {PROJECT_NAME_TEMPLATES[sector][(i - 1) % len(PROJECT_NAME_TEMPLATES[sector])]} "
                f"- {state} Package {i:03d}"
                for i, (sector, state) in enumerate(zip(sectors, states), start=1)
            ],
            "Sector": sectors,
            "State": states,
            "District": [f"District-{i % 30 + 1:02d}" for i in range(rows)],
            "Original_Project_Cost": original_cost.astype(float),
            "Revised_Project_Cost": revised_cost.round(2),
            "Total_Expenditure": total_expenditure.round(2),
            "Planned_Start_Date": planned_start.strftime("%Y-%m-%d"),
            "Planned_End_Date": planned_end.strftime("%Y-%m-%d"),
            "Actual_Start_Date": actual_start.strftime("%Y-%m-%d"),
            "Snapshot_Date": snapshot_date.strftime("%Y-%m-%d"),
            "Actual_End_Date": np.where(
                time_overrun_days > 0,
                (planned_end + pd.to_timedelta(time_overrun_days, unit="D")).strftime("%Y-%m-%d"),
                planned_end.strftime("%Y-%m-%d"),
            ),
            "Planned_Progress": (planned_progress * 100).round(2),
            "Actual_Progress": (actual_progress * 100).round(2),
            "Project_Duration": planned_duration.astype(int),
            "Actual_Duration": (planned_duration + (time_overrun_days / 30).round()).astype(int),
            "Milestones_Total": milestones_total,
            "Milestones_Completed": milestones_completed,
            "Milestones_Delayed": milestones_delayed,
            "Land_Acquisition_Status": rng.choice(LAND_STATUS, rows),
            "Contractor_Performance": rng.choice(CONTRACTOR_PERFORMANCE, rows),
            "Implementation_Issues": implementation_issues,
            "Project_Status": rng.choice(PROJECT_STATUS, rows),
            "Cost_Overrun_Percentage": (cost_overrun_pct * 100).round(2),
            "Time_Overrun_Days": time_overrun_days,
            "Risk_Score": risk_score,
            "Risk_Level": risk_level,
            "Synthetic": True,
            "Data_Origin": "Synthetic demonstration data",
        }
    )

    missing_mask = rng.random((rows, 3)) < 0.025
    for column, index in zip(["District", "Land_Acquisition_Status", "Contractor_Performance"], range(3)):
        data.loc[missing_mask[:, index], column] = np.nan

    duplicate_source = data.iloc[: max(1, rows // 100)].copy()
    duplicate_source["Project_ID"] = duplicate_source["Project_ID"]
    data = pd.concat([data, duplicate_source], ignore_index=True)
    return data


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate labeled synthetic infrastructure project data.")
    parser.add_argument("--rows", type=int, default=500)
    parser.add_argument("--seed", type=int, default=26103)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(__file__).resolve().parent / "projects_synthetic.csv",
    )
    args = parser.parse_args()

    args.output.parent.mkdir(parents=True, exist_ok=True)
    data = generate_synthetic_projects(args.rows, args.seed)
    data.to_csv(args.output, index=False)
    print(f"Wrote {len(data)} synthetic rows to {args.output}")


if __name__ == "__main__":
    main()
