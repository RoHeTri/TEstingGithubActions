from fastapi import APIRouter, Depends, HTTPException

from app.models.worker import (
    Worker,
    WorkerRegistration,
    WorkerHealthUpdate,
    WorkerListResponse,
    WorkerRegistrationResponse,
    ThroughputMetrics
)
from app.services.worker_service import WorkerService
from app.services.redis_client import get_redis

router = APIRouter(prefix="/api/v1", tags=["Workers"])


async def get_worker_service():
    redis_client = await get_redis()
    return WorkerService(redis_client)


@router.get("/workers", response_model=WorkerListResponse)
async def list_workers(
    service: WorkerService = Depends(get_worker_service)
):
    """List all registered workers and their status."""
    workers = await service.list_workers()
    active_count = sum(1 for w in workers if w.status.value == "active")
    return WorkerListResponse(
        workers=workers,
        total=len(workers),
        active_count=active_count
    )


@router.post("/workers", response_model=WorkerRegistrationResponse)
async def register_worker(
    registration: WorkerRegistration,
    service: WorkerService = Depends(get_worker_service)
):
    """Register a new worker microservice."""
    worker = await service.register_worker(registration)
    return WorkerRegistrationResponse(
        success=True,
        worker_id=worker.worker_id,
        registered_at=worker.registered_at
    )


@router.delete("/workers/{worker_id}")
async def deregister_worker(
    worker_id: str,
    service: WorkerService = Depends(get_worker_service)
):
    """Deregister a worker microservice."""
    success = await service.deregister_worker(worker_id)
    if not success:
        raise HTTPException(status_code=404, detail=f"Worker {worker_id} not found")
    return {"success": True, "message": f"Worker {worker_id} deregistered"}


@router.put("/workers/{worker_id}/health", response_model=Worker)
async def update_worker_health(
    worker_id: str,
    health: WorkerHealthUpdate,
    service: WorkerService = Depends(get_worker_service)
):
    """Update worker heartbeat and health status."""
    worker = await service.update_health(worker_id, health)
    if not worker:
        raise HTTPException(status_code=404, detail=f"Worker {worker_id} not found")
    return worker


@router.get("/metrics/throughput", response_model=ThroughputMetrics)
async def get_throughput_metrics(
    service: WorkerService = Depends(get_worker_service)
):
    """Get current throughput metrics."""
    return await service.get_throughput_metrics()
