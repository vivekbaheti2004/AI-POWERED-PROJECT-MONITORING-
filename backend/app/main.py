import csv
import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.database import Base, SessionLocal, engine
from app.models import Alert, FinancialSnapshot, ProgressSnapshot, Project, User
from app.core.security import hash_password
from app.api.auth import router as auth_router
from app.api.projects import router as projects_router
from app.api.intelligence import router as intelligence_router
from app.api.users import router as users_router
from app.api.reports import router as reports_router
from app.api.analytics import router as analytics_router


logger = logging.getLogger(__name__)
SYNTHETIC_DATA_PATH = (
    Path(__file__).resolve().parents[2] / "data" / "synthetic" / "projects_synthetic.csv"
)
SYNTHETIC_REQUIRED_COLUMNS = {
    "Project_ID",
    "Project_Name",
    "Sector",
    "State",
    "District",
    "Original_Project_Cost",
    "Revised_Project_Cost",
    "Total_Expenditure",
    "Planned_Start_Date",
    "Planned_End_Date",
    "Actual_Start_Date",
    "Snapshot_Date",
    "Actual_End_Date",
    "Planned_Progress",
    "Actual_Progress",
    "Implementation_Issues",
    "Project_Status",
    "Synthetic",
    "Data_Origin",
}


def seed_synthetic_projects(db):
    with SYNTHETIC_DATA_PATH.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames is None or not SYNTHETIC_REQUIRED_COLUMNS.issubset(reader.fieldnames):
            raise ValueError(f"Synthetic project CSV is missing required columns: {SYNTHETIC_DATA_PATH}")
        rows = list(reader)

    existing_projects = {
        project.external_project_code: project
        for project in db.query(Project).filter(Project.external_project_code.like("SYN-%")).all()
    }
    seen_codes = set()
    imported_count = 0
    renamed_count = 0

    for row_number, row in enumerate(rows, start=2):
        project_code = row["Project_ID"].strip()
        if not project_code:
            raise ValueError(f"Missing Project_ID in synthetic project CSV row {row_number}")
        if row["Synthetic"].strip().lower() != "true" or row["Data_Origin"].strip() != "Synthetic demonstration data":
            raise ValueError(f"CSV row {row_number} is not labeled as synthetic demonstration data")
        if project_code in seen_codes:
            continue
        seen_codes.add(project_code)
        existing_project = existing_projects.get(project_code)
        if existing_project:
            project_number = project_code[4:]
            old_default_name = (
                f"Synthetic Infrastructure Project {int(project_number)}"
                if project_number.isdigit()
                else ""
            )
            if old_default_name and existing_project.is_synthetic and existing_project.name == old_default_name:
                existing_project.name = row["Project_Name"]
                renamed_count += 1
            continue

        project = Project(
            external_project_code=project_code,
            name=row["Project_Name"],
            sector=row["Sector"],
            state=row["State"],
            district=row["District"] or None,
            original_cost=float(row["Original_Project_Cost"]),
            revised_cost=float(row["Revised_Project_Cost"]),
            planned_start=row["Planned_Start_Date"] or None,
            planned_end=row["Planned_End_Date"] or None,
            actual_start=row["Actual_Start_Date"] or None,
            actual_end=row["Actual_End_Date"] or None,
            status=row["Project_Status"],
            is_synthetic=True,
        )
        db.add(project)
        db.flush()
        db.add(FinancialSnapshot(
            project_id=project.id,
            snapshot_date=row["Snapshot_Date"],
            total_expenditure=float(row["Total_Expenditure"]),
            committed_expenditure=0,
            revised_cost=float(row["Revised_Project_Cost"]),
        ))
        db.add(ProgressSnapshot(
            project_id=project.id,
            snapshot_date=row["Snapshot_Date"],
            planned_progress=float(row["Planned_Progress"]),
            actual_progress=float(row["Actual_Progress"]),
            implementation_issues=int(row["Implementation_Issues"]),
        ))
        imported_count += 1

    return imported_count, renamed_count


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if settings.environment == "development":
            demo_users = [
                ("admin@paimana.ai", "System Administrator", "Admin@123", "Administrator"),
                ("manager@paimana.ai", "Demo Project Manager", "Manager@123", "Project Manager"),
                ("decision@paimana.ai", "Demo Decision Maker", "Decision@123", "Decision Maker"),
            ]
            for email, full_name, password, role in demo_users:
                exists = db.query(User).filter(User.email == email).first()
                if not exists:
                    db.add(User(
                        email=email,
                        full_name=full_name,
                        hashed_password=hash_password(password),
                        role=role,
                    ))
        if db.query(Project).count() == 0:
            db.add_all([
                Project(external_project_code="SYN-DEMO-001", name="Synthetic Highway Upgrade", sector="Roads", state="Maharashtra", district="Pune", original_cost=125000000, revised_cost=138000000, status="At Risk", is_synthetic=True),
                Project(external_project_code="SYN-DEMO-002", name="Synthetic Rural Water Network", sector="Water", state="Rajasthan", district="Ajmer", original_cost=78000000, revised_cost=82000000, status="On Track", is_synthetic=True),
            ])
        if settings.environment == "development":
            today = datetime.now(timezone.utc).date().isoformat()
            demo_values = {
                "SYN-DEMO-001": {
                    "planned": 60,
                    "actual": 42,
                    "issues": 3,
                    "expenditure": 76000000,
                    "committed": 9000000,
                },
                "SYN-DEMO-002": {
                    "planned": 40,
                    "actual": 38,
                    "issues": 0,
                    "expenditure": 28000000,
                    "committed": 4000000,
                },
            }
            for code, values in demo_values.items():
                project = db.query(Project).filter(Project.external_project_code == code).first()
                if not project:
                    continue
                if not db.query(ProgressSnapshot).filter(ProgressSnapshot.project_id == project.id).first():
                    db.add(ProgressSnapshot(
                        project_id=project.id,
                        snapshot_date=today,
                        planned_progress=values["planned"],
                        actual_progress=values["actual"],
                        implementation_issues=values["issues"],
                    ))
                if not db.query(FinancialSnapshot).filter(FinancialSnapshot.project_id == project.id).first():
                    db.add(FinancialSnapshot(
                        project_id=project.id,
                        snapshot_date=today,
                        total_expenditure=values["expenditure"],
                        committed_expenditure=values["committed"],
                        revised_cost=project.revised_cost,
                    ))
                if values["planned"] - values["actual"] >= 15 and not db.query(Alert).filter(
                    Alert.project_id == project.id,
                    Alert.category == "Progress",
                    Alert.status == "Open",
                ).first():
                    db.add(Alert(
                        project_id=project.id,
                        category="Progress",
                        severity="High",
                        explanation=f"Actual progress is {values['planned'] - values['actual']}% behind planned progress.",
                        recommended_action="Review resource allocation and agree a milestone recovery plan.",
                    ))
        if settings.environment == "development":
            imported_count, renamed_count = seed_synthetic_projects(db)
            if imported_count or renamed_count:
                logger.info(
                    "Loaded %d and renamed %d synthetic projects from %s",
                    imported_count,
                    renamed_count,
                    SYNTHETIC_DATA_PATH,
                )
        db.commit()
    finally:
        db.close()
    yield


app = FastAPI(
    title="PAIMANA-AI API",
    version="0.1.0",
    description="Infrastructure project monitoring and decision-support API",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.cors_origins.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(auth_router, prefix="/api/v1")
app.include_router(projects_router, prefix="/api/v1")
app.include_router(intelligence_router, prefix="/api/v1")
app.include_router(users_router, prefix="/api/v1")
app.include_router(reports_router, prefix="/api/v1")
app.include_router(analytics_router, prefix="/api/v1")


@app.get("/health")
def health():
    return {"status": "ok", "service": settings.app_name, "environment": settings.environment}
