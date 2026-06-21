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
py -3.11 -m venv .venv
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

## Accounting Entries Endpoint

Retrieve the 20 most recent accounting entries for a user:

```text
GET /api/users/{user_id}/accouting_entries
```

Example:

```powershell
curl.exe "http://127.0.0.1:8080/api/users/48hdcH8tHwYw6gbx3JCdOCftOXJ3/accouting_entries"
```

The response contains the entries in descending creation-date order and an opaque cursor for the
next page:

```json
{
  "items": [
    {
      "item": {
        "id": "b0d5b44e-03d4-49b0-9ac2-3ab4c0bb47c9",
        "user_id": "48hdcH8tHwYw6gbx3JCdOCftOXJ3",
        "created_at": 1624738207,
        "source": "game_prize_coins",
        "coins": 1,
        "coins_balance": 19973
      },
      "metadata": {
        "user_id": "48hdcH8tHwYw6gbx3JCdOCftOXJ3",
        "created_at_epoch": 1624738207.0
      }
    }
  ],
  "count": 20,
  "page_size": 20,
  "links": {
    "next_cursor": "<opaque-cursor>"
  }
}
```

Pass `links.next_cursor` as the `cursor` query parameter to retrieve the next page:

```powershell
curl.exe "http://127.0.0.1:8080/api/users/48hdcH8tHwYw6gbx3JCdOCftOXJ3/accouting_entries?cursor=<opaque-cursor>"
```

## Validation

Run the fast unit and API tests without Docker:

```powershell
.\.venv\Scripts\python.exe -m pytest backend\tests -m "not integration"
```

Run the live integration tests against the seeded DynamoDB Local instance:

```powershell
docker compose up -d dynamodb
.\.venv\Scripts\python.exe -m pytest backend\tests -m integration
```

Run the complete validation suite:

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
