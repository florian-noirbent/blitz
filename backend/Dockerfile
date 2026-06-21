FROM python:3.11-slim

WORKDIR /workspace

COPY backend/requirements-dev.txt backend/requirements-dev.txt
COPY backend/requirements.txt backend/requirements.txt

RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r backend/requirements-dev.txt
