from sqlalchemy.orm import Session

from app.models import FinancialSnapshot, ProgressSnapshot, Project


def risk_score(project: Project, db: Session) -> dict:
    progress = (
        db.query(ProgressSnapshot)
        .filter(ProgressSnapshot.project_id == project.id)
        .order_by(ProgressSnapshot.snapshot_date.desc())
        .first()
    )
    financial = (
        db.query(FinancialSnapshot)
        .filter(FinancialSnapshot.project_id == project.id)
        .order_by(FinancialSnapshot.snapshot_date.desc())
        .first()
    )
    milestones_delayed = sum(1 for milestone in project.milestones if milestone.status == "Delayed")
    schedule_lag = max(progress.planned_progress - progress.actual_progress, 0) if progress else 0
    issues = progress.implementation_issues if progress else 0
    budget_deviation = 0
    if financial and project.revised_cost:
        budget_deviation = max(financial.total_expenditure / project.revised_cost - 1, 0)

    components = {
        "financial_risk": round(min(budget_deviation / 0.25, 1) * 30, 1),
        "schedule_risk": round(min(schedule_lag / 35, 1) * 30, 1),
        "milestone_risk": round(min(milestones_delayed / 5, 1) * 20, 1),
        "implementation_risk": round(min(issues / 8, 1) * 20, 1),
    }
    score = round(sum(components.values()), 1)
    level = "Critical" if score >= 75 else "High" if score >= 55 else "Moderate" if score >= 35 else "Low"
    return {"risk_score": score, "risk_level": level, "components": components}
