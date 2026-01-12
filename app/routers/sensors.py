from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional
from datetime import datetime

from app.models.sensor import (
    SensorReading,
    SensorReadingResponse,
    SensorListResponse,
    IngestResponse,
    SensorInfo
)
from app.services.sensor_service import SensorService
from app.services.redis_client import get_redis
from app.utils.time_utils import utc_now

router = APIRouter(prefix="/api/v1/sensors", tags=["Sensors"])


async def get_sensor_service():
    redis_client = await get_redis()
    return SensorService(redis_client)


@router.post("/data", response_model=IngestResponse)
async def ingest_sensor_data(
    reading: SensorReading,
    service: SensorService = Depends(get_sensor_service)
):
    """Ingest a sensor reading and store it in Redis."""
    try:
        await service.ingest_reading(reading)
        return IngestResponse(
            success=True,
            sensor_id=reading.sensor_id,
            timestamp=reading.timestamp
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to ingest data: {str(e)}")


@router.get("/{sensor_id}/data", response_model=List[SensorReadingResponse])
async def get_sensor_data(
    sensor_id: str,
    limit: int = Query(default=10, le=100, description="Number of readings to return"),
    service: SensorService = Depends(get_sensor_service)
):
    """Retrieve the latest readings for a specific sensor."""
    readings = await service.get_latest_readings(sensor_id, limit)
    if not readings:
        raise HTTPException(status_code=404, detail=f"No data found for sensor {sensor_id}")
    return readings


@router.get("/{sensor_id}/data/range", response_model=List[SensorReadingResponse])
async def get_sensor_data_range(
    sensor_id: str,
    start_time: datetime = Query(..., description="Start time (ISO format)"),
    end_time: datetime = Query(..., description="End time (ISO format)"),
    limit: int = Query(default=100, le=1000, description="Maximum readings to return"),
    service: SensorService = Depends(get_sensor_service)
):
    """Retrieve sensor readings within a specific time range."""
    if start_time >= end_time:
        raise HTTPException(status_code=400, detail="start_time must be before end_time")

    readings = await service.get_readings_range(sensor_id, start_time, end_time, limit)
    return readings


@router.get("", response_model=SensorListResponse)
async def list_sensors(
    service: SensorService = Depends(get_sensor_service)
):
    """List all registered sensors with their metadata."""
    sensors = await service.list_sensors()
    return SensorListResponse(sensors=sensors, total=len(sensors))
