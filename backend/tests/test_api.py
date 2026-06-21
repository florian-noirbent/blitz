import base64
import json
from typing import Any
from unittest.mock import Mock, patch

import pytest
from backend.app.api import routes
from backend.app.main import app
from backend.app.models.accounting import (
    AccountingEntriesResponse,
    AccountingEntryMetadata,
    AccountingEntryResponse,
    PaginationLinks,
)
from backend.app.services.accounting_entries import AccountingEntriesRepository
from fastapi.testclient import TestClient


def _cursor(payload: Any) -> str:
    return base64.urlsafe_b64encode(json.dumps(payload).encode()).decode()


def test_healthcheck(client: TestClient) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_swagger_and_openapi_are_available(client: TestClient) -> None:
    docs_response = client.get("/docs")
    schema_response = client.get("/openapi.json")

    assert docs_response.status_code == 200
    assert schema_response.status_code == 200
    assert schema_response.json()["info"]["title"] == "Blitz Backend Assignment API"


def test_route_returns_repository_response(client: TestClient) -> None:
    expected = AccountingEntriesResponse(
        items=[
            AccountingEntryResponse(
                item={"id": "entry-1", "user_id": "user-1"},
                metadata=AccountingEntryMetadata(user_id="user-1", created_at_epoch=1.0),
            )
        ],
        count=1,
        page_size=20,
        links=PaginationLinks(next_cursor="next"),
    )
    repository = Mock()
    repository.list_for_user.return_value = expected

    with patch.object(routes, "AccountingEntriesRepository", return_value=repository):
        response = client.get("/api/users/user-1/accouting_entries", params={"cursor": "current"})

    assert response.status_code == 200
    assert response.json() == expected.model_dump()
    repository.list_for_user.assert_called_once_with(user_id="user-1", cursor="current")


def test_route_converts_cursor_value_error_to_400(client: TestClient) -> None:
    repository = Mock()
    repository.list_for_user.side_effect = ValueError("Invalid cursor.")

    with patch.object(routes, "AccountingEntriesRepository", return_value=repository):
        response = client.get("/api/users/user-1/accouting_entries", params={"cursor": "bad"})

    assert response.status_code == 400
    assert response.json() == {"detail": "Invalid cursor."}


@pytest.mark.parametrize(
    "payload",
    [
        [],
        None,
        {
            "last_evaluated_key": {
                "pk": "entry-1",
                "sk": "accounting_entry",
                "gsi1_n_pk": "accounting_entry:user:user-1",
                "gsi1_n_sk": 42,
                "unexpected_key": "not-allowed",
            }
        },
    ],
)
def test_non_object_cursor_returns_400(payload: Any) -> None:
    repository = AccountingEntriesRepository.__new__(AccountingEntriesRepository)
    repository._table = Mock()  # type: ignore[attr-defined]

    with (
        patch.object(routes, "AccountingEntriesRepository", return_value=repository),
        TestClient(app, raise_server_exceptions=False) as client,
    ):
        response = client.get(
            "/api/users/user-1/accouting_entries", params={"cursor": _cursor(payload)}
        )

    assert response.status_code == 400
    assert response.json() == {"detail": "Invalid cursor."}
