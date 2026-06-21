import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    aws_access_key_id: str = os.getenv("AWS_ACCESS_KEY_ID", "test")
    aws_secret_access_key: str = os.getenv("AWS_SECRET_ACCESS_KEY", "test")
    dynamodb_endpoint_url: str = os.getenv("DYNAMODB_ENDPOINT_URL", "http://localhost:8000/")
    dynamodb_region: str = os.getenv("DYNAMODB_REGION", "us-east-1")
    dynamodb_table_name: str = os.getenv("DYNAMODB_TABLE_NAME", "accounting-sample")
    page_size: int = 20


settings = Settings()
