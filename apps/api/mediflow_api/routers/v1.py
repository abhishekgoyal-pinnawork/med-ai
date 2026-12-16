"""Versioned /api/v1 router."""

from fastapi import APIRouter
from pydantic import BaseModel

from mediflow.platform.config import get_settings

router = APIRouter(prefix="/api/v1", tags=["v1"])


class ApiInfoResponse(BaseModel):
    """Basic service metadata returned by /api/v1/info."""

    name: str
    version: str
    environment: str
    api_version: str = "v1"


@router.get("/info", response_model=ApiInfoResponse)
async def get_api_info() -> ApiInfoResponse:
    """Return non-sensitive service metadata."""
    settings = get_settings()
    return ApiInfoResponse(
        name=settings.app_name,
        version=settings.app_version,
        environment=settings.app_env,
    )
