from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str = Field(description="Current liveness status of the API.", examples=["ok"])


class AccountingEntryMetadata(BaseModel):
    user_id: str = Field(description="Normalized user identifier extracted from the item.")
    created_at_epoch: float = Field(
        description="Normalized sortable timestamp derived from the item creation fields."
    )


class AccountingEntryResponse(BaseModel):
    item: dict[str, Any] = Field(description="Full DynamoDB item returned as JSON-safe data.")
    metadata: AccountingEntryMetadata = Field(
        description="Normalized metadata exposed to make item ordering and filtering explicit."
    )


class PaginationLinks(BaseModel):
    next_cursor: str | None = Field(
        default=None,
        description="Opaque cursor to pass on the next request to fetch the following page.",
    )


class AccountingEntriesResponse(BaseModel):
    items: list[AccountingEntryResponse] = Field(
        description="Page of accounting entry items ordered by creation date descending."
    )
    count: int = Field(description="Number of items returned in this page.", examples=[20])
    page_size: int = Field(description="Configured page size for this endpoint.", examples=[20])
    links: PaginationLinks = Field(description="Pagination cursors for subsequent fetches.")


class ErrorResponse(BaseModel):
    detail: str = Field(description="Human-readable error detail.")
