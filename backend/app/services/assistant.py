from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models import FinancialSnapshot, Milestone, ProgressSnapshot, Project
from app.services.risk import risk_score


def _latest(db: Session, model, project_id: str):
    return (
        db.query(model)
        .filter(model.project_id == project_id)
        .order_by(model.snapshot_date.desc())
        .first()
    )


def _project_reference(project: Project, db: Session) -> dict:
    progress = _latest(db, ProgressSnapshot, project.id)
    financial = _latest(db, FinancialSnapshot, project.id)
    risk = risk_score(project, db)
    return {
        "project_id": project.id,
        "project_code": project.external_project_code,
        "project_name": project.name,
        "sector": project.sector,
        "state": project.state,
        "status": project.status,
        "is_synthetic": project.is_synthetic,
        "risk_score": risk["risk_score"],
        "risk_level": risk["risk_level"],
        "planned_progress": progress.planned_progress if progress else None,
        "actual_progress": progress.actual_progress if progress else None,
        "progress_snapshot_date": progress.snapshot_date if progress else None,
        "implementation_issues": progress.implementation_issues if progress else None,
        "original_cost": project.original_cost,
        "revised_cost": project.revised_cost,
        "expenditure": financial.total_expenditure if financial else None,
        "committed_expenditure": financial.committed_expenditure if financial else None,
        "financial_snapshot_date": financial.snapshot_date if financial else None,
        "delayed_milestones": sum(1 for milestone in project.milestones if milestone.status == "Delayed"),
    }


def _recommendations(reference: dict) -> list[str]:
    actions = []
    if reference["risk_score"] >= 75:
        actions.append("Escalate the project for an urgent cross-functional recovery review.")
    components = risk_score_by_name(reference)
    if components.get("schedule_risk", 0) >= 10:
        actions.append("Review the critical path and agree a dated schedule-recovery plan.")
    if components.get("financial_risk", 0) >= 10:
        actions.append("Reconcile expenditure and commitments against the latest approved budget.")
    if components.get("milestone_risk", 0) > 0:
        actions.append("Assign owners and target dates to delayed milestones.")
    if components.get("implementation_risk", 0) >= 5:
        actions.append("Assign owners and due dates to unresolved implementation issues.")
    if not actions:
        actions.append("Continue routine monitoring and update progress and financial snapshots on schedule.")
    return actions


def risk_score_by_name(reference: dict) -> dict:
    return reference.get("risk_components", {})


def _find_project(db: Session, question: str, project_id: str | None) -> Project | None:
    if project_id:
        return db.query(Project).filter(Project.id == project_id).first()
    normalized = question.casefold()
    for project in db.query(Project).all():
        if project.external_project_code.casefold() in normalized or project.id.casefold() in normalized:
            return project
    matches = [
        project for project in db.query(Project).all()
        if project.name.casefold() in normalized
    ]
    return matches[0] if len(matches) == 1 else None


def answer_project_question(
    question: str,
    db: Session,
    project_id: str | None = None,
) -> dict:
    normalized = question.casefold()
    projects = db.query(Project).order_by(Project.name).all()
    selected = _find_project(db, question, project_id)
    references = []

    if project_id and not selected:
        return _response(
            "I couldn't find a project with that ID in the accessible project records.",
            "project_lookup",
            [],
        )

    if selected:
        reference = _project_reference(selected, db)
        reference["risk_components"] = risk_score(selected, db)["components"]
        references = [reference]
        if any(word in normalized for word in ("recommend", "action", "improve", "reduce risk", "next step")):
            actions = _recommendations(reference)
            return _response(
                f"Recommended follow-up for {selected.name}: " + " ".join(actions),
                "recommendations",
                references,
            )
        if any(word in normalized for word in ("risk", "critical", "high risk")):
            components = reference["risk_components"]
            top_component = max(components, key=components.get)
            return _response(
                f"{selected.name} has a {reference['risk_level']} risk score of "
                f"{reference['risk_score']}/100. The largest score component is "
                f"{top_component.replace('_', ' ')} ({components[top_component]} points). "
                "These are indicators from current records, not verified causes.",
                "project_risk",
                references,
            )
        if any(word in normalized for word in ("financial", "expenditure", "budget", "cost", "overrun")):
            return _response(
                f"{selected.name} has an original cost of {reference['original_cost']:,.2f} and "
                f"revised cost of {reference['revised_cost']:,.2f}. Latest recorded expenditure is "
                f"{reference['expenditure'] if reference['expenditure'] is not None else 'not available'}. "
                "A revised budget is not a predicted final overrun.",
                "project_financials",
                references,
            )
        if any(word in normalized for word in ("progress", "behind", "delay", "delayed", "slippage", "why")):
            if reference["actual_progress"] is None:
                details = "No progress snapshot is available yet."
            else:
                lag = round(reference["planned_progress"] - reference["actual_progress"], 1)
                details = (
                    f"Latest snapshot shows {reference['actual_progress']}% actual versus "
                    f"{reference['planned_progress']}% planned progress (a {lag} percentage-point gap), "
                    f"dated {reference['progress_snapshot_date']}. Recorded implementation issues: "
                    f"{reference['implementation_issues'] if reference['implementation_issues'] is not None else 'not available'}."
                )
            return _response(
                f"{details} This describes recorded indicators; it does not establish a verified cause.",
                "project_progress",
                references,
            )
        return _response(
            f"Current application record for {selected.name} ({selected.external_project_code}). "
            f"Risk is {reference['risk_level']} at {reference['risk_score']}/100. "
            f"Latest progress is {reference['actual_progress']}% actual versus "
            f"{reference['planned_progress']}% planned. Missing snapshot fields are returned as null.",
            "project_detail",
            references,
        )

    if any(word in normalized for word in ("milestone", "milestones")):
        for project in projects:
            for milestone in project.milestones:
                if milestone.status.casefold() == "delayed":
                    references.append({
                        "project_id": project.id,
                        "project_code": project.external_project_code,
                        "project_name": project.name,
                        "milestone": milestone.name,
                        "planned_date": milestone.planned_date,
                        "actual_date": milestone.actual_date,
                        "status": milestone.status,
                    })
        answer = (
            f"Found {len(references)} delayed milestone record(s)."
            if references else "No milestones are currently marked delayed in the project records."
        )
        return _response(answer, "delayed_milestones", references)

    if any(word in normalized for word in ("recommend", "recommendation", "action", "reduce risk", "improve")):
        ranked = sorted(
            (_project_reference(project, db) for project in projects),
            key=lambda row: row["risk_score"],
            reverse=True,
        )
        for reference in ranked[:5]:
            project = next(project for project in projects if project.id == reference["project_id"])
            reference["risk_components"] = risk_score(
                project, db
            )["components"]
            reference["recommended_actions"] = _recommendations(reference)
        return _response(
            "Recommendations are based on recorded progress, expenditure, milestone, and issue fields. "
            "They are suggested follow-ups, not verified causes.",
            "recommendations",
            ranked[:5],
        )

    if any(word in normalized for word in ("financial", "expenditure", "budget", "cost", "overrun")):
        total_budget = 0.0
        total_expenditure = 0.0
        for project in projects:
            reference = _project_reference(project, db)
            total_budget += project.revised_cost or project.original_cost
            if reference["expenditure"] is not None:
                total_expenditure += reference["expenditure"]
            reference["budget_revision_percent"] = round(
                ((project.revised_cost or project.original_cost) - project.original_cost)
                / project.original_cost * 100,
                1,
            )
            references.append(reference)
        return _response(
            f"Latest recorded portfolio expenditure is {total_expenditure:,.2f} against "
            f"revised budgets totaling {total_budget:,.2f}. This is a database summary, "
            "not a predicted final cost overrun.",
            "financial_summary",
            references,
        )

    if any(word in normalized for word in ("progress", "behind", "delay", "delayed", "slippage")):
        for project in projects:
            reference = _project_reference(project, db)
            if reference["actual_progress"] is not None:
                reference["progress_lag_percentage_points"] = round(
                    reference["planned_progress"] - reference["actual_progress"], 1
                )
                references.append(reference)
        references.sort(
            key=lambda row: row.get("progress_lag_percentage_points", 0),
            reverse=True,
        )
        return _response(
            f"Found progress snapshots for {len(references)} project(s), ordered by planned-versus-actual lag.",
            "progress_summary",
            references,
        )

    if any(word in normalized for word in ("risk", "critical", "high risk")):
        references = [_project_reference(project, db) for project in projects]
        references.sort(key=lambda row: row["risk_score"], reverse=True)
        high_risk = [row for row in references if row["risk_score"] >= 55]
        return _response(
            f"{len(high_risk)} project(s) currently score High or Critical (55+). "
            "Scores are calculated from the current application records.",
            "risk_summary",
            high_risk if high_risk else references,
        )

    if any(word in normalized for word in ("project", "portfolio", "list", "show")):
        references = [_project_reference(project, db) for project in projects]
        return _response(
            f"Found {len(references)} project(s) in the accessible application database.",
            "project_list",
            references,
        )

    return _response(
        "I can answer questions about project details, portfolio risk, progress delays, milestones, "
        "financial snapshots, and recommended follow-up. Try one of the suggested questions.",
        "help",
        [],
    )


def _response(answer: str, intent: str, references: list[dict]) -> dict:
    return {
        "answer": answer,
        "intent": intent,
        "source": "application database",
        "as_of": datetime.now(timezone.utc).isoformat(),
        "references": references,
    }
