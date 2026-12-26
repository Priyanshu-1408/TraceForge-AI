from fastapi import APIRouter

from app.schemas.system import HealthResponse

router = APIRouter(tags=["system"])


@router.get("/health")
async def health() -> HealthResponse:
    """Report process liveness without probing external services."""
    return HealthResponse()
