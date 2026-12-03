from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    id = Column(String, primary_key=True, default=lambda: str(uuid4()))
    email = Column(String, unique=True, nullable=False, index=True)
    full_name = Column(String, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utcnow)


class Project(Base):
    __tablename__ = "projects"
    id = Column(String, primary_key=True, default=lambda: str(uuid4()))
    external_project_code = Column(String, unique=True, nullable=False, index=True)
    name = Column(String, nullable=False)
    sector = Column(String, nullable=False)
    state = Column(String, nullable=False)
    district = Column(String)
    original_cost = Column(Float, nullable=False)
    revised_cost = Column(Float)
    planned_start = Column(String)
    planned_end = Column(String)
    actual_start = Column(String)
    actual_end = Column(String)
    status = Column(String, default="On Track")
    is_synthetic = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)
    financials = relationship("FinancialSnapshot", back_populates="project")
    progress = relationship("ProgressSnapshot", back_populates="project")
    milestones = relationship("Milestone", back_populates="project")
    alerts = relationship("Alert", back_populates="project")


class FinancialSnapshot(Base):
    __tablename__ = "project_financials"
    id = Column(String, primary_key=True, default=lambda: str(uuid4()))
    project_id = Column(String, ForeignKey("projects.id"), nullable=False, index=True)
    snapshot_date = Column(String, nullable=False)
    total_expenditure = Column(Float, nullable=False)
    committed_expenditure = Column(Float, default=0)
    revised_cost = Column(Float)
    project = relationship("Project", back_populates="financials")


class ProgressSnapshot(Base):
    __tablename__ = "project_progress"
    id = Column(String, primary_key=True, default=lambda: str(uuid4()))
    project_id = Column(String, ForeignKey("projects.id"), nullable=False, index=True)
    snapshot_date = Column(String, nullable=False)
    planned_progress = Column(Float, nullable=False)
    actual_progress = Column(Float, nullable=False)
    implementation_issues = Column(Integer, default=0)
    project = relationship("Project", back_populates="progress")


class Milestone(Base):
    __tablename__ = "project_milestones"
    id = Column(String, primary_key=True, default=lambda: str(uuid4()))
    project_id = Column(String, ForeignKey("projects.id"), nullable=False, index=True)
    name = Column(String, nullable=False)
    planned_date = Column(String, nullable=False)
    actual_date = Column(String)
    status = Column(String, default="Pending")
    weight = Column(Float, default=1)
    project = relationship("Project", back_populates="milestones")


class RiskAssessment(Base):
    __tablename__ = "risk_assessments"
    id = Column(String, primary_key=True, default=lambda: str(uuid4()))
    project_id = Column(String, ForeignKey("projects.id"), nullable=False, index=True)
    assessment_date = Column(String, nullable=False)
    risk_score = Column(Float, nullable=False)
    risk_level = Column(String, nullable=False)
    component_scores = Column(Text)
    model_version = Column(String)


class Prediction(Base):
    __tablename__ = "predictions"
    id = Column(String, primary_key=True, default=lambda: str(uuid4()))
    project_id = Column(String, ForeignKey("projects.id"), nullable=False, index=True)
    prediction_type = Column(String, nullable=False)
    prediction_date = Column(String, nullable=False)
    predicted_value = Column(Float, nullable=False)
    probability = Column(Float)
    model_version = Column(String)


class Alert(Base):
    __tablename__ = "alerts"
    id = Column(String, primary_key=True, default=lambda: str(uuid4()))
    project_id = Column(String, ForeignKey("projects.id"), nullable=False, index=True)
    category = Column(String, nullable=False)
    severity = Column(String, nullable=False)
    explanation = Column(Text, nullable=False)
    recommended_action = Column(Text, nullable=False)
    status = Column(String, default="Open")
    created_at = Column(DateTime, default=utcnow)
    acknowledged_at = Column(DateTime)
    resolved_at = Column(DateTime)
    project = relationship("Project", back_populates="alerts")


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(String, primary_key=True, default=lambda: str(uuid4()))
    actor_email = Column(String)
    action = Column(String, nullable=False)
    resource_type = Column(String, nullable=False)
    resource_id = Column(String)
    details = Column(Text)
    timestamp = Column(DateTime, default=utcnow)
