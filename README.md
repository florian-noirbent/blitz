# Blitz Backend Assignment

This repository contains a backend-only scaffold for the Blitz take-home:

- FastAPI service on `http://127.0.0.1:8080`
- fully documented Swagger UI and OpenAPI schema
- DynamoDB Local seeded from the provided snapshot
- Docker Compose orchestration
- VS Code tasks and launch configs
- integration test that exercises the real API against the seeded DynamoDB dataset

## Requirements

- Python `3.11`
- Docker Desktop

## Local Setup

1. Create and populate the venv:

```powershell
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
```

2. Start DynamoDB and the API:

```powershell
docker compose up --build
```

3. Open:

- API health: `http://127.0.0.1:8080/api/health`
- Swagger UI: `http://127.0.0.1:8080/docs`
- OpenAPI JSON: `http://127.0.0.1:8080/openapi.json`

## Validation

```powershell
.\.venv\Scripts\python.exe -m ruff check backend
.\.venv\Scripts\python.exe -m black --check backend
.\.venv\Scripts\python.exe -m mypy --config-file backend\pyproject.toml backend
.\.venv\Scripts\python.exe -m pytest backend\tests
```

## Project Layout

- `backend/` application code, config, models, and tests
- `assets/` provided DynamoDB snapshot and original bootstrap script
- `.vscode/` task and debug automation
- `ASSIGNMENT.md` local copy of the take-home brief
