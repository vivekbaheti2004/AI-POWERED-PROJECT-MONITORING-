from datetime import datetime, timezone
import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Alert, FinancialSnapshot, ProgressSnapshot, Project, RiskAssessment
from app.schemas import AssistantRequest, SimulationRequest
from app.core.security import get_current_user
from app.services.risk import risk_score


router = APIRouter(prefix="/intelligence", tags=["intelligence"])


@router.post("/projects/{project_id}/risk")
def assess_risk(project_id: str, db: Session = Depends(get_db), user=Depends(get_current_user)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    result = risk_score(project, db)
    assessment = RiskAssessment(
        project_id=project_id,
        assessment_date=datetime.now(timezone.utc).date().isoformat(),
        risk_score=result["risk_score"],
        risk_level=result["risk_level"],
        component_scores=json.dumps(result["components"]),
        model_version="transparent-index-v1",
    )
    db.add(assessment)
    db.commit()
    return result


@router.post("/simulation")
def simulate(request: SimulationRequest, db: Session = Depends(get_db), user=Depends(get_current_user)):
    project = db.query(Project).filter(Project.id == request.project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    baseline = risk_score(project, db)
    progress = db.query(ProgressSnapshot).filter(ProgressSnapshot.project_id == project.id).order_by(ProgressSnapshot.snapshot_date.desc()).first()
    baseline_actual = progress.actual_progress if progress else 50
    resource_effect = request.resource_change_percent / 100
    timeline_effect = request.timeline_change_days
    budget_effect = request.budget_change_percent / 100
    simulated_progress = max(0, min(100, baseline_actual + resource_effect * 18))
    simulated_risk = max(0, min(100, baseline["risk_score"] - resource_effect * 10 - budget_effect * 5 + abs(timeline_effect) / 365 * 8))
    return {
        "project_id": project.id,
        "project_name": project.name,
        "simulated": True,
        "baseline_risk_score": baseline["risk_score"],
        "simulated_risk_score": round(simulated_risk, 1),
        "estimated_progress_percent": round(simulated_progress, 1),
        "estimated_completion_shift_days": round(timeline_effect),
        "estimated_financial_change": round(project.revised_cost * budget_effect, 2),
        "disclaimer": "Hypothetical scenario only. This simplified method is not a trained outcome forecast.",
    }


@router.get("/alerts")
def list_alerts(status: str | None = None, db: Session = Depends(get_db), user=Depends(get_current_user)):
    query = db.query(Alert)
    if status:
        query = query.filter(Alert.status == status)
    return query.order_by(Alert.created_at.desc()).all()


@router.post("/alerts/{alert_id}/acknowledge")
def acknowledge_alert(alert_id: str, db: Session = Depends(get_db), user=Depends(get_current_user)):
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.status = "Acknowledged"
    alert.acknowledged_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(alert)
    return alert


@router.post("/assistant")
def assistant(request: AssistantRequest, db: Session = Depends(get_db), user=Depends(get_current_user)):
    from app.services.assistant import answer_project_question

    return answer_project_question(request.question, db, request.project_id)
