from fastapi import FastAPI

from .api.routes import router

app = FastAPI(
    title="Blitz Backend Assignment API",
    summary="Paginated accounting entries API backed by the provided DynamoDB Local snapshot.",
    description=(
        "This service exposes the Blitz take-home endpoint for retrieving accounting entries by "
        "user ID. Swagger UI is intentionally documented so the assignment can be explored and "
        "validated interactively."
    ),
    version="0.1.0",
    contact={"name": "Candidate Workspace"},
    license_info={"name": "Private take-home exercise"},
    servers=[
        {"url": "http://127.0.0.1:8080", "description": "Local development server"},
    ],
    openapi_tags=[
        {
            "name": "Accounting",
            "description": "Endpoints for browsing accounting entries and validating the service.",
        }
    ],
)
app.include_router(router)
