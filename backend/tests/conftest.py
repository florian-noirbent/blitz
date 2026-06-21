import os

os.environ.setdefault("AWS_ACCESS_KEY_ID", "test")
os.environ.setdefault("AWS_SECRET_ACCESS_KEY", "test")
os.environ.setdefault("DYNAMODB_ENDPOINT_URL", "http://localhost:8000/")
os.environ.setdefault("DYNAMODB_REGION", "us-east-1")
os.environ.setdefault("DYNAMODB_TABLE_NAME", "accounting-sample")
