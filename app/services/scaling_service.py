import redis.asyncio as redis

from app.models.scaling import ScalingRecommendation, ScalingAction, ScalingConfig
from app.services.worker_service import WorkerService
from app.services.sensor_service import SensorService
from app.config import get_settings

settings = get_settings()


class ScalingService:
    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
        self.worker_service = WorkerService(redis_client)
        self.sensor_service = SensorService(redis_client)

    async def get_scaling_recommendation(self) -> ScalingRecommendation:
        # Get current metrics
        throughput, _ = await self.sensor_service.get_current_throughput()
        active_workers = await self.worker_service.get_active_worker_count()

        # Ensure at least 1 worker for calculations
        if active_workers == 0:
            active_workers = 1

        # Calculate thresholds
        scale_up_limit = active_workers * settings.scale_up_threshold
        scale_down_limit = active_workers * settings.scale_down_threshold
        current_capacity = active_workers * settings.worker_capacity

        # Determine scaling action
        if throughput > scale_up_limit:
            action = ScalingAction.SCALE_UP
            # Calculate needed workers (ceiling division)
            needed_workers = int((throughput / settings.worker_capacity) + 1)
            recommended_workers = min(needed_workers, settings.max_workers)
            reason = f"Throughput ({throughput:.0f} msg/s) exceeds capacity ({scale_up_limit} msg/s at {settings.scale_up_threshold} msg/s per worker)"
        elif throughput < scale_down_limit and active_workers > settings.min_workers:
            action = ScalingAction.SCALE_DOWN
            # Calculate optimal workers
            needed_workers = max(int(throughput / settings.scale_down_threshold) + 1, settings.min_workers)
            recommended_workers = max(needed_workers, settings.min_workers)
            reason = f"Throughput ({throughput:.0f} msg/s) is below threshold ({scale_down_limit} msg/s at {settings.scale_down_threshold} msg/s per worker)"
        else:
            action = ScalingAction.NO_ACTION
            recommended_workers = active_workers
            reason = f"Throughput ({throughput:.0f} msg/s) is within acceptable range ({scale_down_limit}-{scale_up_limit} msg/s)"

        # Calculate utilization
        utilization = (throughput / current_capacity * 100) if current_capacity > 0 else 0

        return ScalingRecommendation(
            current_throughput=round(throughput, 2),
            active_workers=active_workers,
            recommended_action=action,
            recommended_workers=recommended_workers,
            reason=reason,
            capacity_per_worker=settings.worker_capacity,
            current_capacity=current_capacity,
            utilization_percent=round(utilization, 1)
        )

    def get_scaling_config(self) -> ScalingConfig:
        return ScalingConfig(
            worker_capacity=settings.worker_capacity,
            scale_up_threshold=settings.scale_up_threshold,
            scale_down_threshold=settings.scale_down_threshold,
            min_workers=settings.min_workers,
            max_workers=settings.max_workers
        )
