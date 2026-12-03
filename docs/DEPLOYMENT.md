# Deployment Guide

## Development

Use SQLite locally by keeping `DATABASE_URL=sqlite:///./paimana.db`. Start FastAPI on port 8000 and Vite on port 5173.

## Docker Compose

1. Copy `.env.example` to `.env`.
2. Replace both example secrets.
3. Run `docker compose up --build`.
4. Open `http://localhost`.
5. Open `http://localhost:8000/docs` for API documentation.

## Public deployment

Before internet deployment:

- Replace JWT and database secrets.
- Use a managed PostgreSQL service or Docker secret storage.
- Configure HTTPS and a trusted public CORS origin.
- Create real administrator accounts and remove or change demo credentials.
- Enable centralized logs and database backups.
- Replace synthetic data with a reviewed licensed dataset.
- Run migrations through Alembic if production schema evolution is needed.
- Set an external LLM provider only with server-side environment variables.

## Health check

The backend exposes `GET /health`. It returns service status and environment mode.
