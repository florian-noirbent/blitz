import base64
import json
from typing import Any

import pytest
from backend.app.dynamodb import get_dynamodb_resource
from botocore.exceptions import EndpointConnectionError
from fastapi.testclient import TestClient

pytestmark = pytest.mark.integration

MANY_ENTRIES_USER_ID = "48hdcH8tHwYw6gbx3JCdOCftOXJ3"
EXACTLY_160_ENTRIES_USER_ID = "4dw5eEhhRFZtumYMRS20gaGFBii1"
MISSING_USER_ID = "user-that-does-not-exist"


def _cursor(payload: Any) -> str:
    return base64.urlsafe_b64encode(json.dumps(payload).encode()).decode()


@pytest.fixture(scope="module", autouse=True)
def require_seeded_dynamodb() -> None:
    try:
        table = get_dynamodb_resource().Table("accounting-sample")
        table.load()
    except EndpointConnectionError as error:
        pytest.fail(
            "DynamoDB Local is unavailable at http://localhost:8000. "
            "Start it with `docker compose up -d dynamodb` before running integration tests. "
            f"Original error: {error}"
        )


def _assert_page(payload: dict[str, Any], user_id: str, expected_count: int) -> None:
    assert payload["count"] == expected_count
    assert payload["page_size"] == 20
    assert len(payload["items"]) == expected_count
    assert all(item["metadata"]["user_id"] == user_id for item in payload["items"])
    timestamps = [item["metadata"]["created_at_epoch"] for item in payload["items"]]
    assert timestamps == sorted(timestamps, reverse=True)


def test_two_pages_are_ordered_and_do_not_overlap(client: TestClient) -> None:
    path = f"/api/users/{MANY_ENTRIES_USER_ID}/accouting_entries"
    first_response = client.get(path)
    assert first_response.status_code == 200
    first = first_response.json()
    _assert_page(first, MANY_ENTRIES_USER_ID, 20)
    assert first["links"]["next_cursor"] is not None

    second_response = client.get(path, params={"cursor": first["links"]["next_cursor"]})
    assert second_response.status_code == 200
    second = second_response.json()
    _assert_page(second, MANY_ENTRIES_USER_ID, 20)

    first_ids = {item["item"]["id"] for item in first["items"]}
    second_ids = {item["item"]["id"] for item in second["items"]}
    assert first_ids.isdisjoint(second_ids)
    assert first["links"]["next_cursor"] != second["links"]["next_cursor"]


def test_exact_page_boundary_ends_with_empty_page(client: TestClient) -> None:
    path = f"/api/users/{EXACTLY_160_ENTRIES_USER_ID}/accouting_entries"
    cursor = None
    seen_ids: set[str] = set()

    for _ in range(8):
        response = client.get(path, params={"cursor": cursor} if cursor else None)
        assert response.status_code == 200
        payload = response.json()
        _assert_page(payload, EXACTLY_160_ENTRIES_USER_ID, 20)
        page_ids = {item["item"]["id"] for item in payload["items"]}
        assert seen_ids.isdisjoint(page_ids)
        seen_ids.update(page_ids)
        cursor = payload["links"]["next_cursor"]
        assert cursor is not None

    assert len(seen_ids) == 160
    terminal_response = client.get(path, params={"cursor": cursor})
    assert terminal_response.status_code == 200
    terminal = terminal_response.json()
    assert terminal["items"] == []
    assert terminal["count"] == 0
    assert terminal["links"]["next_cursor"] is None


def test_unknown_user_returns_empty_page(client: TestClient) -> None:
    response = client.get(f"/api/users/{MISSING_USER_ID}/accouting_entries")
    assert response.status_code == 200
    assert response.json() == {
        "items": [],
        "count": 0,
        "page_size": 20,
        "links": {"next_cursor": None},
    }


def test_cursor_cannot_be_reused_for_another_user(client: TestClient) -> None:
    source_path = f"/api/users/{MANY_ENTRIES_USER_ID}/accouting_entries"
    source_response = client.get(source_path)
    assert source_response.status_code == 200
    cursor = source_response.json()["links"]["next_cursor"]

    response = client.get(
        f"/api/users/{EXACTLY_160_ENTRIES_USER_ID}/accouting_entries",
        params={"cursor": cursor},
    )

    assert response.status_code == 400
    assert response.json() == {"detail": "Invalid cursor."}


@pytest.mark.parametrize(
    "cursor",
    [
        "not-base64",
        _cursor([]),
        _cursor(None),
        _cursor({}),
        _cursor({"last_evaluated_key": "not-a-dictionary"}),
    ],
)
def test_invalid_cursors_return_documented_400(client: TestClient, cursor: str) -> None:
    response = client.get(
        f"/api/users/{MANY_ENTRIES_USER_ID}/accouting_entries", params={"cursor": cursor}
    )
    assert response.status_code == 400
    assert response.json() == {"detail": "Invalid cursor."}
