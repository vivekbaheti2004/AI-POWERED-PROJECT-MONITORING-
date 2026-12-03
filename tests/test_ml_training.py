from pathlib import Path
import sys

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ml" / "preprocessing"))

from pipeline import point_in_time_features


def test_feature_builder_never_exposes_future_targets():
    frame = pd.DataFrame(
        {
            "Cost_to_Date_Ratio": [0.5],
            "Budget_Deviation": [0.1],
            "Schedule_Slippage": [0.2],
            "Milestone_Delay_Ratio": [0.3],
            "Expenditure_Risk": [0.1],
            "Implementation_Issues": [2],
            "Milestones_Delayed": [1],
            "Cost_Overrun_Percentage": [11.0],
            "Time_Overrun_Days": [44],
            "Risk_Score": [62],
        }
    )

    features = point_in_time_features(frame)

    forbidden = {"Cost_Overrun_Percentage", "Time_Overrun_Days", "Risk_Score"}
    assert forbidden.isdisjoint(features.columns)
