from functools import lru_cache
from typing import Any

import boto3

from .config import settings


@lru_cache(maxsize=1)
def get_dynamodb_resource() -> Any:
    return boto3.resource(
        "dynamodb",
        aws_access_key_id=settings.aws_access_key_id,
        aws_secret_access_key=settings.aws_secret_access_key,
        region_name=settings.dynamodb_region,
        endpoint_url=settings.dynamodb_endpoint_url,
    )
