from fastapi import APIRouter, Depends

from app.models.scaling import ScalingRecommendation, ScalingConfig
from app.services.scaling_service import ScalingService
from app.services.redis_client import get_redis

router = APIRouter(prefix="/api/v1/scaling", tags=["Scaling"])


async def get_scaling_service():
    redis_client = await get_redis()
    return ScalingService(redis_client)


@router.get("/recommendation", response_model=ScalingRecommendation)
async def get_scaling_recommendation(
    service: ScalingService = Depends(get_scaling_service)
):
    """
    Get scaling recommendation based on current throughput.

    Scaling Rules:
    - Each worker can handle ~1500 messages/second
    - SCALE_UP: throughput > (workers × 1500)
    - SCALE_DOWN: throughput < (workers × 1000)
    - Minimum 1 worker, maximum 10 workers
    """
    return await service.get_scaling_recommendation()


@router.get("/config", response_model=ScalingConfig)
async def get_scaling_config(
    service: ScalingService = Depends(get_scaling_service)
):
    """Get current scaling configuration."""
    return service.get_scaling_config()
