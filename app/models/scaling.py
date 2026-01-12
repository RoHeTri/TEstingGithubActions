from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum


class ScalingAction(str, Enum):
    SCALE_UP = "SCALE_UP"
    SCALE_DOWN = "SCALE_DOWN"
    NO_ACTION = "NO_ACTION"


class ScalingRecommendation(BaseModel):
    current_throughput: float = Field(..., description="Current messages per second")
    active_workers: int = Field(..., description="Number of active workers")
    recommended_action: ScalingAction
    recommended_workers: int = Field(..., description="Recommended number of workers")
    reason: str = Field(..., description="Explanation for the recommendation")
    capacity_per_worker: int = Field(..., description="Max msg/s per worker")
    current_capacity: float = Field(..., description="Current total capacity")
    utilization_percent: float = Field(..., description="Current capacity utilization")

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "current_throughput": 5000,
                    "active_workers": 3,
                    "recommended_action": "SCALE_UP",
                    "recommended_workers": 5,
                    "reason": "Throughput exceeds 1500 msg/s per worker",
                    "capacity_per_worker": 1500,
                    "current_capacity": 4500,
                    "utilization_percent": 111.1
                }
            ]
        }
    }


class ScalingConfig(BaseModel):
    worker_capacity: int
    scale_up_threshold: int
    scale_down_threshold: int
    min_workers: int
    max_workers: int
