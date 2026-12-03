from pathlib import Path
import os
import sys

from fastapi.testclient import TestClient


BACKEND = Path(__file__).resolve().parents[1] / "backend"
os.chdir(BACKEND)
sys.path.insert(0, str(BACKEND))

from app.main import app


client = TestClient(app)
with client:
    pass


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_login_and_projects_workflow():
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@paimana.ai", "password": "Admin@123"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    projects = client.get("/api/v1/projects", headers=headers)
    assert projects.status_code == 200
    assert len(projects.json()) >= 2
    csv_projects = [
        project for project in projects.json()
        if project["external_project_code"].startswith("SYN-0")
    ]
    assert len(csv_projects) == 500
    assert all(project["is_synthetic"] for project in csv_projects)
    project_names = [project["name"] for project in csv_projects]
    assert len(set(project_names)) == 500
    assert all(not name.startswith("Synthetic Infrastructure Project ") for name in project_names)

    summary = client.get("/api/v1/analytics/summary", headers=headers)
    assert summary.status_code == 200
    data = summary.json()
    assert data["total_projects"] == len(projects.json())
    assert sum(data["risk_distribution"].values()) == data["total_projects"]
    assert data["refreshed_from_database"] is True

    assistant = client.post(
        "/api/v1/intelligence/assistant",
        headers=headers,
        json={"question": "What is the current progress for SYN-DEMO-001?"},
    )
    assert assistant.status_code == 200
    answer = assistant.json()
    assert answer["intent"] == "project_progress"
    assert answer["source"] == "application database"
    assert answer["references"][0]["project_code"] == "SYN-DEMO-001"

    missing = client.post(
        "/api/v1/intelligence/assistant",
        headers=headers,
        json={"question": "Show details", "project_id": "not-a-project"},
    )
    assert missing.status_code == 200
    assert missing.json()["references"] == []


def test_project_route_requires_authentication():
    response = client.get("/api/v1/projects")
    assert response.status_code == 401
