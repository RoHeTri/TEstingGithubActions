from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import sensors, workers, scaling
from app.services.redis_client import RedisClient


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Initialize Redis connection
    await RedisClient.get_client()
    yield
    # Shutdown: Close Redis connection
    await RedisClient.close()


app = FastAPI(
    title="IoT Data Ingestion & Microservice Manager",
    description="""
    Real-time IoT data ingestion platform with:
    - Sensor data ingestion and storage in Redis
    - Worker microservice management
    - Throughput-based scaling recommendations
    """,
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(sensors.router)
app.include_router(workers.router)
app.include_router(scaling.router)


@app.get("/", tags=["Health"])
async def root():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "IoT Data Ingestion Platform",
        "version": "1.0.0"
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """Detailed health check."""
    try:
        redis_client = await RedisClient.get_client()
        await redis_client.ping()
        redis_status = "connected"
    except Exception as e:
        redis_status = f"error: {str(e)}"

    return {
        "status": "healthy" if redis_status == "connected" else "degraded",
        "redis": redis_status
    }
