from backend.app.main import app
from backend.app.services.accounting_entries import AccountingEntriesRepository
from fastapi.testclient import TestClient


def test_healthcheck() -> None:
    client = TestClient(app)
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_swagger_and_openapi_are_available() -> None:
    client = TestClient(app)
    docs_response = client.get("/docs")
    schema_response = client.get("/openapi.json")

    assert docs_response.status_code == 200
    assert schema_response.status_code == 200
    assert schema_response.json()["info"]["title"] == "Blitz Backend Assignment API"


def test_list_accounting_entries_for_seeded_user() -> None:
    repository = AccountingEntriesRepository()
    user_id = repository.discover_seed_user_id()

    client = TestClient(app)
    response = client.get(f"/api/users/{user_id}/accouting_entries")
    assert response.status_code == 200

    payload = response.json()
    assert isinstance(payload["items"], list)
    assert payload["count"] <= 20
    assert payload["page_size"] == 20
    assert "links" in payload
    assert "next_cursor" in payload["links"]

    created_at_epochs = []
    for item in payload["items"]:
        assert item["metadata"]["user_id"] == user_id
        created_at_epochs.append(item["metadata"]["created_at_epoch"])

    assert created_at_epochs == sorted(created_at_epochs, reverse=True)
