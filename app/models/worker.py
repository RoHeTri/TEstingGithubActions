from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum


class WorkerStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    UNHEALTHY = "unhealthy"


class WorkerRegistration(BaseModel):
    worker_id: str = Field(..., description="Unique worker identifier")
    metadata: Optional[dict] = None

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "worker_id": "worker-001",
                    "metadata": {"region": "us-east-1", "version": "1.0.0"}
                }
            ]
        }
    }


class Worker(BaseModel):
    worker_id: str
    status: WorkerStatus = WorkerStatus.ACTIVE
    registered_at: datetime
    last_heartbeat: datetime
    processed_count: int = 0
    metadata: Optional[dict] = None

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "worker_id": "worker-001",
                    "status": "active",
                    "registered_at": "2024-01-15T10:00:00Z",
                    "last_heartbeat": "2024-01-15T10:30:00Z",
                    "processed_count": 15000
                }
            ]
        }
    }


class WorkerHealthUpdate(BaseModel):
    processed_count: Optional[int] = Field(None, description="Total messages processed by worker")
    status: Optional[WorkerStatus] = None


class WorkerListResponse(BaseModel):
    workers: List[Worker]
    total: int
    active_count: int


class WorkerRegistrationResponse(BaseModel):
    success: bool
    worker_id: str
    registered_at: datetime
    message: str = "Worker registered successfully"


class ThroughputMetrics(BaseModel):
    current_throughput: float = Field(..., description="Messages per second")
    window_seconds: int = Field(..., description="Measurement window in seconds")
    total_messages: int = Field(..., description="Total messages in window")
    active_workers: int
    timestamp: datetime
