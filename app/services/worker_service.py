import json
from datetime import datetime
from typing import List, Optional
import redis.asyncio as redis

from app.models.worker import Worker, WorkerStatus, WorkerRegistration, WorkerHealthUpdate, ThroughputMetrics
from app.utils.time_utils import utc_now
from app.config import get_settings
from app.services.sensor_service import SensorService

settings = get_settings()

# Redis key patterns
WORKER_DATA_KEY = "worker:{worker_id}"
WORKERS_SET_KEY = "workers:all"


class WorkerService:
    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client

    async def register_worker(self, registration: WorkerRegistration) -> Worker:
        worker_key = WORKER_DATA_KEY.format(worker_id=registration.worker_id)
        now = utc_now()

        worker = Worker(
            worker_id=registration.worker_id,
            status=WorkerStatus.ACTIVE,
            registered_at=now,
            last_heartbeat=now,
            processed_count=0,
            metadata=registration.metadata
        )

        pipe = self.redis.pipeline()
        pipe.hset(worker_key, mapping={
            "worker_id": worker.worker_id,
            "status": worker.status.value,
            "registered_at": worker.registered_at.isoformat(),
            "last_heartbeat": worker.last_heartbeat.isoformat(),
            "processed_count": str(worker.processed_count),
            "metadata": json.dumps(worker.metadata) if worker.metadata else ""
        })
        pipe.sadd(WORKERS_SET_KEY, registration.worker_id)
        await pipe.execute()

        return worker

    async def deregister_worker(self, worker_id: str) -> bool:
        worker_key = WORKER_DATA_KEY.format(worker_id=worker_id)

        exists = await self.redis.exists(worker_key)
        if not exists:
            return False

        pipe = self.redis.pipeline()
        pipe.delete(worker_key)
        pipe.srem(WORKERS_SET_KEY, worker_id)
        await pipe.execute()

        return True

    async def update_health(self, worker_id: str, health: WorkerHealthUpdate) -> Optional[Worker]:
        worker_key = WORKER_DATA_KEY.format(worker_id=worker_id)

        exists = await self.redis.exists(worker_key)
        if not exists:
            return None

        now = utc_now()
        updates = {"last_heartbeat": now.isoformat()}

        if health.processed_count is not None:
            updates["processed_count"] = str(health.processed_count)

        if health.status is not None:
            updates["status"] = health.status.value
        else:
            updates["status"] = WorkerStatus.ACTIVE.value

        await self.redis.hset(worker_key, mapping=updates)

        return await self.get_worker(worker_id)

    async def get_worker(self, worker_id: str) -> Optional[Worker]:
        worker_key = WORKER_DATA_KEY.format(worker_id=worker_id)
        data = await self.redis.hgetall(worker_key)

        if not data:
            return None

        return self._parse_worker(data)

    async def list_workers(self) -> List[Worker]:
        worker_ids = await self.redis.smembers(WORKERS_SET_KEY)
        workers = []

        for worker_id in worker_ids:
            worker = await self.get_worker(worker_id)
            if worker:
                # Check if worker is inactive (no heartbeat within timeout)
                now = utc_now()
                seconds_since_heartbeat = (now - worker.last_heartbeat).total_seconds()
                if seconds_since_heartbeat > settings.worker_heartbeat_timeout:
                    worker.status = WorkerStatus.INACTIVE
                workers.append(worker)

        return workers

    async def get_active_worker_count(self) -> int:
        workers = await self.list_workers()
        return sum(1 for w in workers if w.status == WorkerStatus.ACTIVE)

    async def get_throughput_metrics(self) -> ThroughputMetrics:
        sensor_service = SensorService(self.redis)
        throughput, total_messages = await sensor_service.get_current_throughput()
        active_workers = await self.get_active_worker_count()

        return ThroughputMetrics(
            current_throughput=round(throughput, 2),
            window_seconds=settings.throughput_window_seconds,
            total_messages=total_messages,
            active_workers=active_workers,
            timestamp=utc_now()
        )

    def _parse_worker(self, data: dict) -> Worker:
        metadata = None
        if data.get("metadata"):
            try:
                metadata = json.loads(data["metadata"])
            except json.JSONDecodeError:
                metadata = None

        return Worker(
            worker_id=data["worker_id"],
            status=WorkerStatus(data.get("status", "active")),
            registered_at=datetime.fromisoformat(data["registered_at"]),
            last_heartbeat=datetime.fromisoformat(data["last_heartbeat"]),
            processed_count=int(data.get("processed_count", 0)),
            metadata=metadata
        )
