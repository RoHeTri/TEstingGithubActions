from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Redis configuration
    redis_url: str = "redis://localhost:6379"

    # Scaling configuration
    worker_capacity: int = 1500  # messages per second per worker
    scale_up_threshold: int = 1500  # scale up when throughput > workers * this
    scale_down_threshold: int = 1000  # scale down when throughput < workers * this
    min_workers: int = 1
    max_workers: int = 10

    # Throughput tracking
    throughput_window_seconds: int = 60  # sliding window for throughput calculation

    # Worker health
    worker_heartbeat_timeout: int = 30  # seconds before worker considered inactive

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache
def get_settings() -> Settings:
    return Settings()
