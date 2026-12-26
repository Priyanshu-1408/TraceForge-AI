from fastapi import APIRouter, Request

from app.schemas.system import InfoResponse

API_VERSION = "v1"
router = APIRouter(prefix=f"/api/{API_VERSION}")


@router.get("/info", tags=["system"])
async def info(request: Request) -> InfoResponse:
    """Return only public service metadata."""
    return InfoResponse(
        name=request.app.title,
        version=request.app.version,
        api_version=API_VERSION,
    )
