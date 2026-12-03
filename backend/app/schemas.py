from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2)
    password: str = Field(min_length=8)
    role: str


class UserOut(BaseModel):
    id: str
    email: str
    full_name: str
    role: str
    is_active: bool


class ProjectCreate(BaseModel):
    external_project_code: str = Field(min_length=2)
    name: str = Field(min_length=2)
    sector: str
    state: str
    district: Optional[str] = None
    original_cost: float = Field(gt=0)
    revised_cost: Optional[float] = Field(default=None, ge=0)
    planned_start: Optional[str] = None
    planned_end: Optional[str] = None
    actual_start: Optional[str] = None
    actual_end: Optional[str] = None
    status: str = "On Track"


class ProjectOut(ProjectCreate):
    id: str
    is_synthetic: bool


class FinancialCreate(BaseModel):
    snapshot_date: str
    total_expenditure: float = Field(ge=0)
    committed_expenditure: float = Field(default=0, ge=0)
    revised_cost: Optional[float] = Field(default=None, ge=0)


class ProgressCreate(BaseModel):
    snapshot_date: str
    planned_progress: float = Field(ge=0, le=100)
    actual_progress: float = Field(ge=0, le=100)
    implementation_issues: int = Field(default=0, ge=0)


class MilestoneCreate(BaseModel):
    name: str
    planned_date: str
    actual_date: Optional[str] = None
    status: str = "Pending"
    weight: float = Field(default=1, gt=0)


class AlertOut(BaseModel):
    id: str
    project_id: str
    category: str
    severity: str
    explanation: str
    recommended_action: str
    status: str
    created_at: datetime


class SimulationRequest(BaseModel):
    project_id: str
    budget_change_percent: float = Field(default=0, ge=-50, le=100)
    timeline_change_days: int = Field(default=0, ge=-365, le=365)
    resource_change_percent: float = Field(default=0, ge=-50, le=100)


class AssistantRequest(BaseModel):
    question: str = Field(min_length=3)
    project_id: Optional[str] = None
