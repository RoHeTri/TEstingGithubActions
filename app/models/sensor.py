from pydantic import BaseModel, Field
from typing import Dict, Any, Optional, List
from datetime import datetime


class SensorMetadata(BaseModel):
    location: Optional[str] = None
    device_type: Optional[str] = None


class SensorReading(BaseModel):
    sensor_id: str = Field(..., description="Unique sensor identifier")
    timestamp: datetime = Field(..., description="Reading timestamp in ISO format")
    readings: Dict[str, float] = Field(..., description="Sensor readings (e.g., temperature, humidity)")
    metadata: Optional[SensorMetadata] = None

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "sensor_id": "sensor-001",
                    "timestamp": "2024-01-15T10:30:00Z",
                    "readings": {"temperature": 23.5, "humidity": 65.2},
                    "metadata": {"location": "warehouse-A", "device_type": "DHT22"}
                }
            ]
        }
    }


class SensorReadingResponse(BaseModel):
    sensor_id: str
    timestamp: datetime
    readings: Dict[str, float]
    metadata: Optional[Dict[str, Any]] = None


class SensorInfo(BaseModel):
    sensor_id: str
    first_seen: datetime
    last_seen: datetime
    reading_count: int


class SensorListResponse(BaseModel):
    sensors: List[SensorInfo]
    total: int


class SensorDataRangeParams(BaseModel):
    start_time: datetime
    end_time: datetime
    limit: int = Field(default=100, le=1000)


class IngestResponse(BaseModel):
    success: bool
    sensor_id: str
    timestamp: datetime
    message: str = "Data ingested successfully"
