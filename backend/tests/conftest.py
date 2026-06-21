import os
from collections.abc import Iterator
from decimal import Decimal
from typing import Any

import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("AWS_ACCESS_KEY_ID", "test")
os.environ.setdefault("AWS_SECRET_ACCESS_KEY", "test")
os.environ.setdefault("DYNAMODB_ENDPOINT_URL", "http://localhost:8000/")
os.environ.setdefault("DYNAMODB_REGION", "us-east-1")
os.environ.setdefault("DYNAMODB_TABLE_NAME", "accounting-sample")

from backend.app.main import app  # noqa: E402


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client


@pytest.fixture
def sample_item() -> dict[str, Any]:
    return {
        "pk": "entry-1",
        "sk": "accounting_entry",
        "id": "entry-1",
        "user_id": "user-1",
        "created_at": Decimal("1625039093"),
        "coins": Decimal("2"),
        "dollars": Decimal("1.25"),
        "gsi1_n_pk": "accounting_entry:user:user-1",
        "gsi1_n_sk": Decimal("1625039093"),
    }
