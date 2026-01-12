import pytest


@pytest.mark.asyncio
async def test_get_scaling_recommendation(client):
    """Test getting scaling recommendation."""
    response = await client.get("/api/v1/scaling/recommendation")
    assert response.status_code == 200
    data = response.json()

    assert "current_throughput" in data
    assert "active_workers" in data
    assert "recommended_action" in data
    assert "recommended_workers" in data
    assert "reason" in data
    assert data["recommended_action"] in ["SCALE_UP", "SCALE_DOWN", "NO_ACTION"]


@pytest.mark.asyncio
async def test_get_scaling_config(client):
    """Test getting scaling configuration."""
    response = await client.get("/api/v1/scaling/config")
    assert response.status_code == 200
    data = response.json()

    assert data["worker_capacity"] == 1500
    assert data["scale_up_threshold"] == 1500
    assert data["scale_down_threshold"] == 1000
    assert data["min_workers"] == 1
    assert data["max_workers"] == 10


@pytest.mark.asyncio
async def test_scaling_with_workers(client):
    """Test scaling recommendation with active workers."""
    # Register some workers
    for i in range(3):
        await client.post(
            "/api/v1/workers",
            json={"worker_id": f"scaling-worker-{i}"}
        )

    response = await client.get("/api/v1/scaling/recommendation")
    assert response.status_code == 200
    data = response.json()

    # With 3 workers and no throughput, should recommend scale down or no action
    assert data["active_workers"] == 3
    assert data["recommended_action"] in ["SCALE_DOWN", "NO_ACTION"]


@pytest.mark.asyncio
async def test_health_endpoint(client):
    """Test the health check endpoint."""
    response = await client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert "redis" in data


@pytest.mark.asyncio
async def test_root_endpoint(client):
    """Test the root endpoint."""
    response = await client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == "IoT Data Ingestion Platform"
