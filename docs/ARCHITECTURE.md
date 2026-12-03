# Phase 1 - Architecture

## Recommended system architecture

React SPA
  -> FastAPI REST API
  -> Service layer
  -> SQLAlchemy repositories
  -> PostgreSQL

The FastAPI service also owns ML pipelines, anomaly detection, report generation, and controlled AI-assistant tools. ML artifacts are versioned and loaded through a dedicated inference service.

## Logical modules

- `app/core`: configuration, security, logging
- `app/api`: versioned HTTP endpoints
- `app/models`: SQLAlchemy entities
- `app/schemas`: Pydantic request and response models
- `app/services`: project, risk, alert, report, assistant, and simulation logic
- `app/database`: engine and session lifecycle
- `ml/preprocessing`: cleaning and feature preparation
- `ml/training`: reproducible model training
- `ml/evaluation`: metrics and baselines
- `ml/explainability`: factor extraction
- `ml/saved_models`: versioned artifacts

## Authentication flow

1. User submits credentials to `/api/v1/auth/login`.
2. Backend validates the password through a modern password hash.
3. FastAPI issues a signed JWT containing subject and role.
4. Protected routes depend on both authentication and role authorization.
5. Auditable mutations create an audit-log entry.

## Prediction flow

1. Receive a project ID and prediction date.
2. Load a point-in-time snapshot.
3. Reject rows that contain prediction-time leakage.
4. Transform features using the saved preprocessing pipeline.
5. Run the selected versioned model.
6. Store inputs, model version, outputs, and timestamp.
7. Return explainable factors and confidence limitations.

## What-if flow

1. Copy the current point-in-time project features.
2. Apply only hypothetical values supplied by the user.
3. Run an explicit simulation method.
4. Mark every result as simulated.
5. Do not overwrite actual project records or predictions.

## Live in-app updates

The dashboard, project list, financial analytics, and alert centre poll their authenticated APIs every five seconds. The API computes summary metrics from the current database records; no dashboard KPI is supplied as a hardcoded live value. A project manager can submit a progress snapshot, and the dashboard and alert count reflect it on the next poll. This is near-real-time application data, not a WebSocket stream or an external government feed.

## AI assistant flow

1. Authenticate and authorize the request.
2. Classify the query into supported read-only intents.
3. Call a backend tool that queries the database.
4. Pass retrieved records to the LLM with strict output instructions.
5. Require project references and role-aware filtering.
6. Return a graceful no-data response when a record is not available.

## Deployment

Docker Compose will provide the React build, FastAPI service, PostgreSQL database, and optional Ollama or external provider configuration. Secrets will be supplied through environment variables and never committed.

