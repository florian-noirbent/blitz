from fastapi import APIRouter, HTTPException, Path, Query

from ..models.accounting import (
    AccountingEntriesResponse,
    ErrorResponse,
    HealthResponse,
)
from ..services.accounting_entries import AccountingEntriesRepository

router = APIRouter(tags=["Accounting"])


@router.get(
    "/api/health",
    response_model=HealthResponse,
    summary="Health check",
    description="Simple liveness endpoint used to confirm that the API process is up.",
)
def health() -> HealthResponse:
    return HealthResponse(status="ok")


@router.get(
    "/api/users/{user_id}/accouting_entries",
    response_model=AccountingEntriesResponse,
    responses={
        400: {
            "model": ErrorResponse,
            "description": "The provided cursor is malformed, invalid, or belongs to another user.",
        }
    },
    summary="List paginated accounting entries for one user",
    description=(
        "Returns up to 20 accounting entry items for the requested user, ordered by creation date "
        "descending. Pass the returned `links.next_cursor` value to fetch the next page."
    ),
    openapi_extra={
        "x-codeSamples": [
            {
                "lang": "bash",
                "label": "Initial page",
                "source": "curl http://127.0.0.1:8080/api/users/yCEErVnmEFTBnX0dSqmc2tnKsyJ3/accouting_entries",
            },
            {
                "lang": "bash",
                "label": "Next page",
                "source": 'curl "http://127.0.0.1:8080/api/users/yCEErVnmEFTBnX0dSqmc2tnKsyJ3/accouting_entries?cursor=<opaque>"',
            },
        ]
    },
)
def get_accounting_entries(
    user_id: str = Path(description="User identifier used to filter accounting entries."),
    cursor: str | None = Query(
        default=None,
        description="Opaque pagination cursor returned by the previous page.",
    ),
) -> AccountingEntriesResponse:
    repository = AccountingEntriesRepository()
    try:
        return repository.list_for_user(user_id=user_id, cursor=cursor)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
