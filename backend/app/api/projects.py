from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    Alert,
    AuditLog,
    FinancialSnapshot,
    Milestone,
    ProgressSnapshot,
    Project,
)
from app.schemas import (
    FinancialCreate,
    MilestoneCreate,
    ProgressCreate,
    ProjectCreate,
    ProjectOut,
)
from app.core.security import get_current_user, require_roles


router = APIRouter(prefix="/projects", tags=["projects"])


def audit(db: Session, user, action: str, resource_id: str):
    db.add(AuditLog(actor_email=user.email, action=action, resource_type="project", resource_id=resource_id))


@router.get("", response_model=list[ProjectOut])
def list_projects(
    sector: str | None = None,
    state: str | None = None,
    status: str | None = None,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    query = db.query(Project)
    if sector:
        query = query.filter(Project.sector == sector)
    if state:
        query = query.filter(Project.state == state)
    if status:
        query = query.filter(Project.status == status)
    return query.order_by(Project.created_at.desc()).all()


@router.post("", response_model=ProjectOut)
def create_project(
    request: ProjectCreate,
    db: Session = Depends(get_db),
    user=Depends(require_roles("Administrator", "Project Manager")),
):
    if db.query(Project).filter(Project.external_project_code == request.external_project_code).first():
        raise HTTPException(status_code=409, detail="Project code already exists")
    project = Project(**request.model_dump(), revised_cost=request.revised_cost or request.original_cost)
    db.add(project)
    db.flush()
    audit(db, user, "create_project", project.id)
    db.commit()
    db.refresh(project)
    return project


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(project_id: str, db: Session = Depends(get_db), user=Depends(get_current_user)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.post("/{project_id}/financials")
def add_financial(
    project_id: str,
    request: FinancialCreate,
    db: Session = Depends(get_db),
    user=Depends(require_roles("Administrator", "Project Manager")),
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    snapshot = FinancialSnapshot(project_id=project_id, **request.model_dump())
    db.add(snapshot)
    audit(db, user, "update_financials", project_id)
    db.commit()
    db.refresh(snapshot)
    return snapshot


@router.post("/{project_id}/progress")
def add_progress(
    project_id: str,
    request: ProgressCreate,
    db: Session = Depends(get_db),
    user=Depends(require_roles("Administrator", "Project Manager")),
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    snapshot = ProgressSnapshot(project_id=project_id, **request.model_dump())
    db.add(snapshot)
    audit(db, user, "update_progress", project_id)
    generate_alerts(db, project)
    db.commit()
    db.refresh(snapshot)
    return snapshot


@router.post("/{project_id}/milestones")
def add_milestone(
    project_id: str,
    request: MilestoneCreate,
    db: Session = Depends(get_db),
    user=Depends(require_roles("Administrator", "Project Manager")),
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    milestone = Milestone(project_id=project_id, **request.model_dump())
    db.add(milestone)
    audit(db, user, "update_milestone", project_id)
    db.commit()
    db.refresh(milestone)
    return milestone


def generate_alerts(db: Session, project: Project):
    latest_progress = (
        db.query(ProgressSnapshot)
        .filter(ProgressSnapshot.project_id == project.id)
        .order_by(ProgressSnapshot.snapshot_date.desc())
        .first()
    )
    if not latest_progress:
        return
    lag = latest_progress.planned_progress - latest_progress.actual_progress
    if lag >= 15:
        alert = (
            db.query(Alert)
            .filter(
                Alert.project_id == project.id,
                Alert.category == "Progress",
                Alert.status == "Open",
            )
            .order_by(Alert.created_at.desc())
            .first()
        )
        if alert:
            alert.explanation = f"Actual progress is {lag:.1f}% behind planned progress."
        else:
            db.add(Alert(
                project_id=project.id,
                category="Progress",
                severity="High",
                explanation=f"Actual progress is {lag:.1f}% behind planned progress.",
                recommended_action="Review resource allocation and milestone recovery plan.",
            ))
