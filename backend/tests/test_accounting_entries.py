import base64
import json
from decimal import Decimal
from typing import Any
from unittest.mock import Mock

import pytest
from backend.app.services.accounting_entries import AccountingEntriesRepository


@pytest.fixture
def repository() -> AccountingEntriesRepository:
    instance = AccountingEntriesRepository.__new__(AccountingEntriesRepository)
    instance._table = Mock()  # type: ignore[attr-defined]
    return instance


def _encode_payload(payload: Any) -> str:
    return base64.urlsafe_b64encode(json.dumps(payload).encode()).decode()


def _last_evaluated_key(user_id: str = "user-1") -> dict[str, Any]:
    return {
        "pk": "entry-1",
        "sk": "accounting_entry",
        "gsi1_n_pk": f"accounting_entry:user:{user_id}",
        "gsi1_n_sk": 42,
    }


def test_cursor_round_trip(repository: AccountingEntriesRepository) -> None:
    key = {**_last_evaluated_key(), "gsi1_n_sk": Decimal("42")}

    cursor = repository._encode_cursor(key)

    assert cursor is not None
    assert repository._decode_cursor(cursor, "user-1") == _last_evaluated_key()


def test_absent_cursor_and_key_encode_as_none(repository: AccountingEntriesRepository) -> None:
    assert repository._encode_cursor(None) is None
    assert repository._decode_cursor(None, "user-1") is None


@pytest.mark.parametrize("cursor", ["not-base64", _encode_payload("not an object")])
def test_malformed_cursor_raises_value_error(
    repository: AccountingEntriesRepository, cursor: str
) -> None:
    with pytest.raises(ValueError, match="Invalid cursor"):
        repository._decode_cursor(cursor, "user-1")


@pytest.mark.parametrize("payload", [[], None, {}])
def test_cursor_payload_must_be_an_object_with_a_key(
    repository: AccountingEntriesRepository, payload: Any
) -> None:
    with pytest.raises(ValueError, match="Invalid cursor"):
        repository._decode_cursor(_encode_payload(payload), "user-1")


def test_cursor_last_evaluated_key_must_be_a_dictionary(
    repository: AccountingEntriesRepository,
) -> None:
    with pytest.raises(ValueError, match="Invalid cursor"):
        repository._decode_cursor(_encode_payload({"last_evaluated_key": "bad"}), "user-1")


@pytest.mark.parametrize(
    "last_evaluated_key",
    [
        {},
        {**_last_evaluated_key(), "pk": ""},
        {**_last_evaluated_key(), "sk": 1},
        {**_last_evaluated_key(), "gsi1_n_pk": None},
        {**_last_evaluated_key(), "gsi1_n_sk": 1.5},
        {**_last_evaluated_key(), "gsi1_n_sk": True},
        {key: value for key, value in _last_evaluated_key().items() if key != "pk"},
        {key: value for key, value in _last_evaluated_key().items() if key != "gsi1_n_sk"},
        {**_last_evaluated_key(), "unexpected_key": "not-allowed"},
    ],
)
def test_cursor_requires_complete_dynamodb_key(
    repository: AccountingEntriesRepository, last_evaluated_key: dict[str, Any]
) -> None:
    cursor = _encode_payload({"last_evaluated_key": last_evaluated_key})

    with pytest.raises(ValueError, match="Invalid cursor"):
        repository._decode_cursor(cursor, "user-1")


def test_cross_user_cursor_is_rejected_before_query(
    repository: AccountingEntriesRepository,
) -> None:
    cursor = repository._encode_cursor(_last_evaluated_key("another-user"))

    with pytest.raises(ValueError, match="Invalid cursor"):
        repository._query_by_user_index("user-1", cursor)

    repository._table.query.assert_not_called()


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (Decimal("1.5"), 1.5),
        (2, 2.0),
        (3.5, 3.5),
        ("4.25", 4.25),
        ("2021-06-30T10:24:53+00:00", 1625048693.0),
        ("2021-06-30T10:24:53Z", 1625048693.0),
        ("", None),
        ("not-a-date", None),
        (object(), None),
    ],
)
def test_to_epoch(
    repository: AccountingEntriesRepository, value: Any, expected: float | None
) -> None:
    assert repository._to_epoch(value) == expected


def test_extract_created_at_supports_preferred_and_inferred_fields(
    repository: AccountingEntriesRepository,
) -> None:
    assert repository._extract_created_at_epoch({"created_at": "12"}) == 12.0
    assert repository._extract_created_at_epoch({"event_time": "13"}) == 13.0
    assert repository._extract_created_at_epoch({"name": "entry"}) == 0.0


@pytest.mark.parametrize("key", ["user_id", "userId", "userID", "accountUserIdentifier"])
def test_extract_user_id_variants(repository: AccountingEntriesRepository, key: str) -> None:
    assert repository._extract_user_id({key: "user-1"}) == "user-1"


def test_extract_user_id_returns_none_when_missing(repository: AccountingEntriesRepository) -> None:
    assert repository._extract_user_id({"id": "entry-1"}) is None


def test_normalize_nested_decimal_values(repository: AccountingEntriesRepository) -> None:
    value = {"whole": Decimal("2"), "fraction": Decimal("1.5"), "items": [Decimal("3")]}
    assert repository._normalize_value(value) == {"whole": 2, "fraction": 1.5, "items": [3]}


def test_serialize_item_adds_normalized_metadata(
    repository: AccountingEntriesRepository, sample_item: dict[str, Any]
) -> None:
    result = repository._serialize_item(sample_item)
    assert result.metadata.user_id == "user-1"
    assert result.metadata.created_at_epoch == 1625039093.0
    assert result.item["coins"] == 2
    assert result.item["dollars"] == 1.25


def test_serialize_item_rejects_missing_user(repository: AccountingEntriesRepository) -> None:
    with pytest.raises(RuntimeError, match="without a usable user ID"):
        repository._serialize_item({"id": "entry-1", "created_at": "1"})


def test_query_uses_user_index_limit_order_and_cursor(
    repository: AccountingEntriesRepository,
) -> None:
    table = repository._table
    table.query.return_value = {"Items": [{"id": "entry-2"}]}
    last_key = _last_evaluated_key()
    cursor = repository._encode_cursor(last_key)

    response = repository._query_by_user_index("user-1", cursor)

    assert response == {"Items": [{"id": "entry-2"}]}
    kwargs = table.query.call_args.kwargs
    assert kwargs["IndexName"] == "gsi1-n-index"
    assert kwargs["Limit"] == 20
    assert kwargs["ScanIndexForward"] is False
    assert kwargs["ExclusiveStartKey"] == last_key
    expression = kwargs["KeyConditionExpression"].get_expression()
    assert expression["operator"] == "="
    assert expression["values"][0].name == "gsi1_n_pk"
    assert expression["values"][1] == "accounting_entry:user:user-1"


def test_list_for_user_builds_response_and_next_cursor(
    repository: AccountingEntriesRepository, sample_item: dict[str, Any]
) -> None:
    last_key = _last_evaluated_key()
    repository._table.query.return_value = {
        "Items": [sample_item],
        "LastEvaluatedKey": last_key,
    }

    result = repository.list_for_user("user-1")

    assert result.count == 1
    assert result.page_size == 20
    assert result.items[0].item["id"] == "entry-1"
    assert result.links.next_cursor is not None
    assert repository._decode_cursor(result.links.next_cursor, "user-1") == last_key


def test_unknown_user_returns_empty_page_without_scanning(
    repository: AccountingEntriesRepository,
) -> None:
    repository._table.query.return_value = {"Items": []}
    repository._table.scan.return_value = {"Items": []}

    result = repository.list_for_user("missing-user")

    assert result.count == 0
    assert result.links.next_cursor is None
    repository._table.scan.assert_not_called()


def test_discover_seed_user_follows_scan_pages(repository: AccountingEntriesRepository) -> None:
    repository._table.scan.side_effect = [
        {"Items": [{"id": "entry-1"}], "LastEvaluatedKey": {"pk": "entry-1"}},
        {"Items": [{"user_id": "user-2"}]},
    ]

    assert repository.discover_seed_user_id() == "user-2"
    assert repository._table.scan.call_args_list[1].kwargs == {
        "ExclusiveStartKey": {"pk": "entry-1"}
    }


def test_discover_seed_user_fails_when_table_has_none(
    repository: AccountingEntriesRepository,
) -> None:
    repository._table.scan.return_value = {"Items": []}
    with pytest.raises(RuntimeError, match="No seed user ID"):
        repository.discover_seed_user_id()
