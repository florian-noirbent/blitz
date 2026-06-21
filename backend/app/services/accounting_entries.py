from __future__ import annotations

import base64
import json
from datetime import datetime
from decimal import Decimal
from typing import Any

from boto3.dynamodb.conditions import Attr, Key

from ..config import settings
from ..dynamodb import get_dynamodb_resource
from ..models.accounting import (
    AccountingEntriesResponse,
    AccountingEntryMetadata,
    AccountingEntryResponse,
    PaginationLinks,
)


class AccountingEntriesRepository:
    def __init__(self) -> None:
        self._table = get_dynamodb_resource().Table(settings.dynamodb_table_name)

    def list_for_user(self, user_id: str, cursor: str | None = None) -> AccountingEntriesResponse:
        response = self._query_by_user_index(user_id=user_id, cursor=cursor)
        items = response.get("Items", [])
        next_cursor = self._encode_cursor(response.get("LastEvaluatedKey"))
        return AccountingEntriesResponse(
            items=[self._serialize_item(item) for item in items],
            count=len(items),
            page_size=settings.page_size,
            links=PaginationLinks(next_cursor=next_cursor),
        )

    def discover_seed_user_id(self) -> str:
        scan_kwargs: dict[str, Any] = {}
        while True:
            response = self._table.scan(**scan_kwargs)
            for item in response.get("Items", []):
                user_id = self._extract_user_id(item)
                if user_id is not None:
                    return user_id
            last_key = response.get("LastEvaluatedKey")
            if last_key is None:
                break
            scan_kwargs["ExclusiveStartKey"] = last_key
        raise RuntimeError("No seed user ID could be discovered from the DynamoDB snapshot.")

    def _fetch_items_for_user(self, user_id: str) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        scan_kwargs: dict[str, Any] = {
            "FilterExpression": Attr("user_id").eq(user_id) | Attr("userId").eq(user_id),
        }
        while True:
            response = self._table.scan(**scan_kwargs)
            items.extend(response.get("Items", []))
            last_key = response.get("LastEvaluatedKey")
            if last_key is None:
                break
            scan_kwargs["ExclusiveStartKey"] = last_key

        if items:
            return items

        scan_kwargs = {}
        while True:
            response = self._table.scan(**scan_kwargs)
            for item in response.get("Items", []):
                if self._extract_user_id(item) == user_id:
                    items.append(item)
            last_key = response.get("LastEvaluatedKey")
            if last_key is None:
                break
            scan_kwargs["ExclusiveStartKey"] = last_key
        return items

    def _query_by_user_index(self, user_id: str, cursor: str | None) -> dict[str, Any]:
        query_kwargs: dict[str, Any] = {
            "IndexName": "gsi1-n-index",
            "KeyConditionExpression": Key("gsi1_n_pk").eq(f"accounting_entry:user:{user_id}"),
            "Limit": settings.page_size,
            "ScanIndexForward": False,
        }
        exclusive_start_key = self._decode_cursor(cursor)
        if exclusive_start_key is not None:
            query_kwargs["ExclusiveStartKey"] = exclusive_start_key
        response: dict[str, Any] = dict(self._table.query(**query_kwargs))
        if response.get("Items"):
            return response

        items = self._fetch_items_for_user(user_id)
        sorted_items = sorted(items, key=self._extract_created_at_epoch, reverse=True)
        return {"Items": sorted_items[: settings.page_size]}

    def _extract_user_id(self, item: dict[str, Any]) -> str | None:
        preferred_keys = ("user_id", "userId", "userID")
        for key in preferred_keys:
            value = item.get(key)
            if isinstance(value, str):
                return value
        for key, value in item.items():
            lowered = key.lower()
            if isinstance(value, str) and "user" in lowered and "id" in lowered:
                return value
        return None

    def _extract_created_at_epoch(self, item: dict[str, Any]) -> float:
        for key in ("created_at", "createdAt", "creation_date", "createdDate", "timestamp", "date"):
            if key in item:
                epoch = self._to_epoch(item[key])
                if epoch is not None:
                    return epoch
        for key, value in item.items():
            lowered = key.lower()
            if "created" in lowered or "date" in lowered or "time" in lowered:
                epoch = self._to_epoch(value)
                if epoch is not None:
                    return epoch
        return 0.0

    def _to_epoch(self, value: Any) -> float | None:
        if isinstance(value, Decimal):
            return float(value)
        if isinstance(value, int | float):
            return float(value)
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                return None
            try:
                return float(stripped)
            except ValueError:
                pass
            try:
                return datetime.fromisoformat(stripped.replace("Z", "+00:00")).timestamp()
            except ValueError:
                return None
        return None

    def _serialize_item(self, item: dict[str, Any]) -> AccountingEntryResponse:
        user_id = self._extract_user_id(item)
        if user_id is None:
            raise RuntimeError("Encountered an item without a usable user ID.")
        return AccountingEntryResponse(
            item=self._normalize_value(item),
            metadata=AccountingEntryMetadata(
                user_id=user_id,
                created_at_epoch=self._extract_created_at_epoch(item),
            ),
        )

    def _normalize_value(self, value: Any) -> Any:
        if isinstance(value, Decimal):
            return int(value) if value == value.to_integral_value() else float(value)
        if isinstance(value, list):
            return [self._normalize_value(item) for item in value]
        if isinstance(value, dict):
            return {key: self._normalize_value(item) for key, item in value.items()}
        return value

    def _encode_cursor(self, last_evaluated_key: dict[str, Any] | None) -> str | None:
        if last_evaluated_key is None:
            return None
        payload = {"last_evaluated_key": self._normalize_value(last_evaluated_key)}
        encoded = json.dumps(payload).encode("utf-8")
        return base64.urlsafe_b64encode(encoded).decode("utf-8")

    def _decode_cursor(self, cursor: str | None) -> dict[str, Any] | None:
        if cursor is None:
            return None
        try:
            payload = json.loads(base64.urlsafe_b64decode(cursor.encode("utf-8")).decode("utf-8"))
        except Exception as error:
            raise ValueError("Invalid cursor.") from error
        last_evaluated_key = payload.get("last_evaluated_key")
        if last_evaluated_key is not None and not isinstance(last_evaluated_key, dict):
            raise ValueError("Invalid cursor.")
        return last_evaluated_key
