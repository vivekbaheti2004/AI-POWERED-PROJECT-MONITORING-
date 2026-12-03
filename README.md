# PAIMANA-AI

PAIMANA-AI is a production-oriented infrastructure project-monitoring and decision-support prototype. It includes project management, transparent risk assessment, synthetic ML evaluation, early warnings, what-if simulation, database-grounded assistant controls, report downloads, JWT authentication, RBAC, Docker, and PostgreSQL support.

> This is not an officially approved government platform. The synthetic demo dataset must not be presented as real government data.

## Quick start

### Start both services on Windows

After dependencies have been installed once, from the project root run:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\start.ps1
```

The script starts any missing services in separate terminals, reuses services that are already ready, uses the same project-local SQLite database every time, and waits for readiness. Keep the service terminals open while using the app. After a computer restart, run this command again.

### 1. Backend

```powershell
cd backend
python -m pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

API documentation: `http://127.0.0.1:8000/docs`

Demo accounts:

- Administrator: `admin@paimana.ai` / `Admin@123`
- Project Manager: `manager@paimana.ai` / `Manager@123`
- Decision Maker: `decision@paimana.ai` / `Decision@123`

### 2. Frontend

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

### 3. Docker

```powershell
Copy-Item .env.example .env
docker compose up --build
```

Open `http://localhost`. The Compose setup uses PostgreSQL, but the backend Docker image does not yet include `psycopg2`; add `psycopg2-binary` to `backend/requirements.txt` before deploying the PostgreSQL Compose target.

## Dataset and ML

Generate the labeled demonstration dataset:

```powershell
python data/synthetic/generate_synthetic.py --rows 500 --seed 26103
python ml/preprocessing/run_pipeline.py
python ml/training/train_models.py
```

All generated project rows are explicitly synthetic. Target fields are excluded from point-in-time feature construction.

In development, the backend loads the unique project records from `data/synthetic/projects_synthetic.csv` into the application database, together with each row's progress and financial snapshot. Repeated project IDs are skipped, and all imported projects remain marked synthetic. This dataset is for demonstration only; it is not real government or infrastructure project data.

## Live in-app updates

While the dashboard, project list, financial analytics, or alert centre is open, it refreshes from the application database every five seconds. Use **Project Management → Record Project Progress** to submit an update; the dashboard and alert centre will reflect it on their next refresh. This is near-real-time for records entered into this app, not a live feed from MoSPI or another external system.

## Tests

```powershell
python -m pytest tests/test_backend_api.py tests/test_data_pipeline.py tests/test_ml_training.py -q
```

Frontend production build:

```powershell
cd frontend
npm run build
```

## Reports

Authenticated users can download project reports:

- CSV: `/api/v1/reports/projects/{project_id}/csv`
- Excel: `/api/v1/reports/projects/{project_id}/xlsx`
- PDF: `/api/v1/reports/projects/{project_id}/pdf`
