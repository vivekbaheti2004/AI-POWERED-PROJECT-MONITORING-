from io import BytesIO

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from openpyxl import Workbook
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Project
from app.core.security import get_current_user


router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/projects/{project_id}/csv")
def project_csv(project_id: str, db: Session = Depends(get_db), user=Depends(get_current_user)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    content = (
        "Field,Value\n"
        f"Project ID,{project.id}\n"
        f"Project Name,{project.name}\n"
        f"Sector,{project.sector}\n"
        f"State,{project.state}\n"
        f"Original Cost,{project.original_cost}\n"
        f"Revised Cost,{project.revised_cost}\n"
        f"Status,{project.status}\n"
    )
    return StreamingResponse(
        iter([content]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="project-{project_id}.csv"'},
    )


@router.get("/projects/{project_id}/xlsx")
def project_xlsx(project_id: str, db: Session = Depends(get_db), user=Depends(get_current_user)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Project Overview"
    rows = [
        ("Field", "Value"),
        ("Project ID", project.id),
        ("Project Name", project.name),
        ("Sector", project.sector),
        ("State", project.state),
        ("Original Cost", project.original_cost),
        ("Revised Cost", project.revised_cost),
        ("Status", project.status),
        ("Data Origin", "Synthetic" if project.is_synthetic else "Application record"),
    ]
    for row in rows:
        sheet.append(row)
    buffer = BytesIO()
    workbook.save(buffer)
    buffer.seek(0)
    return StreamingResponse(
        buffer,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="project-{project_id}.xlsx"'},
    )


@router.get("/projects/{project_id}/pdf")
def project_pdf(project_id: str, db: Session = Depends(get_db), user=Depends(get_current_user)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(50, 800, "PAIMANA-AI Project Report")
    pdf.setFont("Helvetica", 11)
    lines = [
        f"Project ID: {project.id}",
        f"Project Name: {project.name}",
        f"Sector: {project.sector}",
        f"State: {project.state}",
        f"Original Cost: {project.original_cost}",
        f"Revised Cost: {project.revised_cost}",
        f"Status: {project.status}",
        f"Data Origin: {'Synthetic' if project.is_synthetic else 'Application record'}",
    ]
    y = 760
    for line in lines:
        pdf.drawString(50, y, line)
        y -= 24
    pdf.save()
    buffer.seek(0)
    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="project-{project_id}.pdf"'},
    )
