from fastapi import APIRouter
from app.models.schemas import ApiResponse

router = APIRouter()


@router.get("/health")
async def health() -> ApiResponse:
    return ApiResponse(success=True, data={"status": "ok"})
