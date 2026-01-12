import pytest
from datetime import datetime, timezone, timedelta


@pytest.mark.asyncio
async def test_ingest_sensor_data(client):
    """Test ingesting sensor data."""
    response = await client.post(
        "/api/v1/sensors/data",
        json={
            "sensor_id": "sensor-001",
            "timestamp": "2024-01-15T10:30:00Z",
            "readings": {"temperature": 23.5, "humidity": 65.2},
            "metadata": {"location": "warehouse-A", "device_type": "DHT22"}
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["sensor_id"] == "sensor-001"


@pytest.mark.asyncio
async def test_get_sensor_data(client):
    """Test retrieving sensor data after ingestion."""
    # First ingest some data
    await client.post(
        "/api/v1/sensors/data",
        json={
            "sensor_id": "sensor-002",
            "timestamp": "2024-01-15T10:30:00Z",
            "readings": {"temperature": 25.0},
            "metadata": None
        }
    )

    # Then retrieve it
    response = await client.get("/api/v1/sensors/sensor-002/data")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["sensor_id"] == "sensor-002"
    assert data[0]["readings"]["temperature"] == 25.0


@pytest.mark.asyncio
async def test_get_sensor_data_not_found(client):
    """Test retrieving data for non-existent sensor."""
    response = await client.get("/api/v1/sensors/nonexistent/data")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_sensor_data_range(client):
    """Test retrieving sensor data within a time range."""
    # Ingest multiple readings
    base_time = datetime(2024, 1, 15, 10, 0, 0, tzinfo=timezone.utc)

    for i in range(5):
        timestamp = base_time + timedelta(minutes=i * 10)
        await client.post(
            "/api/v1/sensors/data",
            json={
                "sensor_id": "sensor-003",
                "timestamp": timestamp.isoformat(),
                "readings": {"temperature": 20.0 + i}
            }
        )

    # Query range
    start = base_time.isoformat()
    end = (base_time + timedelta(minutes=30)).isoformat()

    response = await client.get(
        f"/api/v1/sensors/sensor-003/data/range?start_time={start}&end_time={end}"
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1


@pytest.mark.asyncio
async def test_list_sensors(client):
    """Test listing all sensors."""
    # Ingest data for multiple sensors
    for i in range(3):
        await client.post(
            "/api/v1/sensors/data",
            json={
                "sensor_id": f"sensor-list-{i}",
                "timestamp": "2024-01-15T10:30:00Z",
                "readings": {"temperature": 20.0 + i}
            }
        )

    response = await client.get("/api/v1/sensors")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 3


@pytest.mark.asyncio
async def test_invalid_time_range(client):
    """Test that invalid time range returns error."""
    response = await client.get(
        "/api/v1/sensors/sensor-001/data/range"
        "?start_time=2024-01-15T12:00:00Z&end_time=2024-01-15T10:00:00Z"
    )
    assert response.status_code == 400
