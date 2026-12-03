from pathlib import Path
import sys

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ml" / "preprocessing"))

from pipeline import clean_projects, point_in_time_features, validate_schema


def test_synthetic_dataset_is_labeled_and_has_required_columns():
    source = ROOT / "data" / "synthetic" / "projects_synthetic.csv"
    frame = pd.read_csv(source)

    assert frame["Synthetic"].eq(True).all()
    assert (frame["Data_Origin"] == "Synthetic demonstration data").all()
    assert validate_schema(frame) == []


def test_clean_projects_removes_duplicates_and_invalid_costs():
    frame = pd.DataFrame(
        {
            "Project_ID": ["P-1", "P-1", "P-2"],
            "Project_Name": ["One", "One duplicate", "Two"],
            "Sector": ["Roads", "Roads", "Water"],
            "State": ["Karnataka", "Karnataka", "Kerala"],
            "Original_Project_Cost": [1000, 1000, 0],
            "Revised_Project_Cost": [1100, 1100, 100],
            "Total_Expenditure": [500, 500, 0],
            "Planned_Start_Date": ["2024-01-01", "2024-01-01", "2024-01-01"],
            "Planned_End_Date": ["2025-01-01", "2025-01-01", "2025-01-01"],
            "Snapshot_Date": ["2024-06-01", "2024-06-01", "2024-06-01"],
            "Actual_Start_Date": ["2024-01-01", "2024-01-01", "2024-01-01"],
            "Actual_End_Date": ["2025-01-01", "2025-01-01", "2025-01-01"],
            "Planned_Progress": [50, 50, 50],
            "Actual_Progress": [40, 40, 40],
            "Milestones_Total": [10, 10, 10],
            "Milestones_Completed": [4, 4, 4],
            "Milestones_Delayed": [1, 1, 1],
            "Implementation_Issues": [1, 1, 1],
            "Cost_Overrun_Percentage": [10, 10, 0],
            "Time_Overrun_Days": [20, 20, 0],
            "Risk_Score": [50, 50, 10],
        }
    )

    clean, report = clean_projects(frame)

    assert len(clean) == 1
    assert report.duplicate_rows == 1
    assert report.clean_rows == 1


def test_point_in_time_features_exclude_outcome_targets():
    frame = pd.DataFrame(
        {
            "Cost_to_Date_Ratio": [0.8],
            "Budget_Deviation": [0.1],
            "Schedule_Slippage": [0.2],
            "Milestone_Delay_Ratio": [0.3],
            "Expenditure_Risk": [0.4],
            "Implementation_Issues": [2],
            "Milestones_Delayed": [1],
            "Cost_Overrun_Percentage": [12.5],
            "Time_Overrun_Days": [30],
        }
    )

    features = point_in_time_features(frame)

    assert "Cost_Overrun_Percentage" not in features
    assert "Time_Overrun_Days" not in features
