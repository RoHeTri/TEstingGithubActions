import json
from datetime import datetime
from typing import List, Optional
import redis.asyncio as redis

from app.models.sensor import SensorReading, SensorReadingResponse, SensorInfo
from app.utils.time_utils import to_timestamp, from_timestamp, utc_now
from app.config import get_settings

settings = get_settings()

# Redis key patterns
SENSOR_DATA_KEY = "sensor:{sensor_id}:data"
SENSOR_META_KEY = "sensor:{sensor_id}:meta"
SENSORS_SET_KEY = "sensors:all"
THROUGHPUT_KEY = "metrics:throughput:{bucket}"


class SensorService:
    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client

    async def ingest_reading(self, reading: SensorReading) -> bool:
        sensor_key = SENSOR_DATA_KEY.format(sensor_id=reading.sensor_id)
        meta_key = SENSOR_META_KEY.format(sensor_id=reading.sensor_id)
        timestamp = to_timestamp(reading.timestamp)

        # Prepare data for storage
        data = {
            "sensor_id": reading.sensor_id,
            "timestamp": reading.timestamp.isoformat(),
            "readings": reading.readings,
            "metadata": reading.metadata.model_dump() if reading.metadata else None
        }

        pipe = self.redis.pipeline()

        # Store reading in sorted set with timestamp as score
        pipe.zadd(sensor_key, {json.dumps(data): timestamp})

        # Register sensor if new
        pipe.sadd(SENSORS_SET_KEY, reading.sensor_id)

        # Update sensor metadata
        now = utc_now()
        pipe.hset(meta_key, mapping={
            "sensor_id": reading.sensor_id,
            "last_seen": now.isoformat()
        })
        pipe.hsetnx(meta_key, "first_seen", now.isoformat())
        pipe.hincrby(meta_key, "reading_count", 1)

        # Track throughput (increment counter for current second bucket)
        bucket = int(now.timestamp())
        throughput_key = THROUGHPUT_KEY.format(bucket=bucket)
        pipe.incr(throughput_key)
        pipe.expire(throughput_key, settings.throughput_window_seconds + 10)

        await pipe.execute()
        return True

    async def get_latest_readings(
        self,
        sensor_id: str,
        limit: int = 10
    ) -> List[SensorReadingResponse]:
        sensor_key = SENSOR_DATA_KEY.format(sensor_id=sensor_id)

        # Get latest readings (highest scores = most recent)
        raw_data = await self.redis.zrevrange(sensor_key, 0, limit - 1)

        readings = []
        for item in raw_data:
            data = json.loads(item)
            readings.append(SensorReadingResponse(
                sensor_id=data["sensor_id"],
                timestamp=datetime.fromisoformat(data["timestamp"]),
                readings=data["readings"],
                metadata=data.get("metadata")
            ))

        return readings

    async def get_readings_range(
        self,
        sensor_id: str,
        start_time: datetime,
        end_time: datetime,
        limit: int = 100
    ) -> List[SensorReadingResponse]:
        sensor_key = SENSOR_DATA_KEY.format(sensor_id=sensor_id)

        start_ts = to_timestamp(start_time)
        end_ts = to_timestamp(end_time)

        # Get readings within time range
        raw_data = await self.redis.zrangebyscore(
            sensor_key,
            min=start_ts,
            max=end_ts,
            start=0,
            num=limit
        )

        readings = []
        for item in raw_data:
            data = json.loads(item)
            readings.append(SensorReadingResponse(
                sensor_id=data["sensor_id"],
                timestamp=datetime.fromisoformat(data["timestamp"]),
                readings=data["readings"],
                metadata=data.get("metadata")
            ))

        return readings

    async def list_sensors(self) -> List[SensorInfo]:
        sensor_ids = await self.redis.smembers(SENSORS_SET_KEY)

        sensors = []
        for sensor_id in sensor_ids:
            meta_key = SENSOR_META_KEY.format(sensor_id=sensor_id)
            meta = await self.redis.hgetall(meta_key)

            if meta:
                sensors.append(SensorInfo(
                    sensor_id=sensor_id,
                    first_seen=datetime.fromisoformat(meta.get("first_seen", utc_now().isoformat())),
                    last_seen=datetime.fromisoformat(meta.get("last_seen", utc_now().isoformat())),
                    reading_count=int(meta.get("reading_count", 0))
                ))

        return sensors

    async def get_current_throughput(self) -> tuple[float, int]:
        now = int(utc_now().timestamp())
        window = settings.throughput_window_seconds

        pipe = self.redis.pipeline()
        for i in range(window):
            bucket = now - i
            throughput_key = THROUGHPUT_KEY.format(bucket=bucket)
            pipe.get(throughput_key)

        results = await pipe.execute()

        total_messages = sum(int(r) for r in results if r is not None)
        throughput = total_messages / window if window > 0 else 0

        return throughput, total_messages
