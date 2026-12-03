from collections import defaultdict

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database import get_db
from app.models import Alert, FinancialSnapshot, Milestone, ProgressSnapshot, Project
from app.services.risk import risk_score


router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/summary")
def portfolio_summary(db: Session = Depends(get_db), user=Depends(get_current_user)):
    projects = db.query(Project).all()
    latest_financials = []
    latest_progress = []
    risk_distribution = {"Low": 0, "Moderate": 0, "High": 0, "Critical": 0}
    at_risk = 0

    for project in projects:
        result = risk_score(project, db)
        risk_distribution[result["risk_level"]] += 1
        if result["risk_level"] in {"High", "Critical"} or project.status in {"At Risk", "Delayed", "On Hold"}:
            at_risk += 1

        financial = (
            db.query(FinancialSnapshot)
            .filter(FinancialSnapshot.project_id == project.id)
            .order_by(FinancialSnapshot.snapshot_date.desc())
            .first()
        )
        if financial:
            latest_financials.append(financial)

        progress = (
            db.query(ProgressSnapshot)
            .filter(ProgressSnapshot.project_id == project.id)
            .order_by(ProgressSnapshot.snapshot_date.desc())
            .first()
        )
        if progress:
            latest_progress.append(progress)

    progress_by_date = defaultdict(list)
    for row in db.query(ProgressSnapshot).order_by(ProgressSnapshot.snapshot_date).all():
        progress_by_date[row.snapshot_date].append(row)
    progress_trend = [
        {
            "date": snapshot_date,
            "planned": round(sum(row.planned_progress for row in rows) / len(rows), 1),
            "actual": round(sum(row.actual_progress for row in rows) / len(rows), 1),
        }
        for snapshot_date, rows in sorted(progress_by_date.items())
    ]

    financial_by_month = defaultdict(lambda: {"expenditure": 0.0, "committed": 0.0})
    for row in db.query(FinancialSnapshot).order_by(FinancialSnapshot.snapshot_date).all():
        month = row.snapshot_date[:7]
        financial_by_month[month]["expenditure"] += row.total_expenditure
        financial_by_month[month]["committed"] += row.committed_expenditure or 0
    financial_trend = [
        {
            "month": month,
            "expenditure": round(values["expenditure"], 2),
            "committed": round(values["committed"], 2),
        }
        for month, values in sorted(financial_by_month.items())
    ]

    total_budget = sum(project.revised_cost or project.original_cost for project in projects)
    total_expenditure = sum(row.total_expenditure for row in latest_financials)
    total_committed = sum(row.committed_expenditure or 0 for row in latest_financials)

    return {
        "total_projects": len(projects),
        "at_risk_projects": at_risk,
        "delayed_milestones": db.query(Milestone).filter(Milestone.status == "Delayed").count(),
        "open_alerts": db.query(Alert).filter(Alert.status == "Open").count(),
        "risk_distribution": risk_distribution,
        "financial_summary": {
            "approved_budget": round(total_budget, 2),
            "expenditure": round(total_expenditure, 2),
            "committed": round(total_committed, 2),
            "utilization_percent": round(total_expenditure / total_budget * 100, 1) if total_budget else 0,
        },
        "progress_trend": progress_trend,
        "financial_trend": financial_trend,
        "refreshed_from_database": True,
    }
