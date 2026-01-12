import pytest


@pytest.mark.asyncio
async def test_register_worker(client):
    """Test registering a new worker."""
    response = await client.post(
        "/api/v1/workers",
        json={
            "worker_id": "worker-001",
            "metadata": {"region": "us-east-1"}
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["worker_id"] == "worker-001"


@pytest.mark.asyncio
async def test_list_workers(client):
    """Test listing all workers."""
    # Register some workers
    for i in range(3):
        await client.post(
            "/api/v1/workers",
            json={"worker_id": f"worker-list-{i}"}
        )

    response = await client.get("/api/v1/workers")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 3


@pytest.mark.asyncio
async def test_update_worker_health(client):
    """Test updating worker health/heartbeat."""
    # Register worker first
    await client.post(
        "/api/v1/workers",
        json={"worker_id": "worker-health-test"}
    )

    # Update health
    response = await client.put(
        "/api/v1/workers/worker-health-test/health",
        json={"processed_count": 1000}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["worker_id"] == "worker-health-test"
    assert data["processed_count"] == 1000


@pytest.mark.asyncio
async def test_update_health_nonexistent_worker(client):
    """Test updating health for non-existent worker."""
    response = await client.put(
        "/api/v1/workers/nonexistent-worker/health",
        json={"processed_count": 100}
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_deregister_worker(client):
    """Test deregistering a worker."""
    # Register worker first
    await client.post(
        "/api/v1/workers",
        json={"worker_id": "worker-to-delete"}
    )

    # Deregister
    response = await client.delete("/api/v1/workers/worker-to-delete")
    assert response.status_code == 200
    assert response.json()["success"] is True


@pytest.mark.asyncio
async def test_deregister_nonexistent_worker(client):
    """Test deregistering non-existent worker."""
    response = await client.delete("/api/v1/workers/nonexistent")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_throughput_metrics(client):
    """Test getting throughput metrics."""
    response = await client.get("/api/v1/metrics/throughput")
    assert response.status_code == 200
    data = response.json()
    assert "current_throughput" in data
    assert "active_workers" in data
