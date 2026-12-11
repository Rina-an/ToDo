import pytest
from fastapi import status


@pytest.mark.asyncio
async def test_prediction_requires_history(client, auth_headers):
    response = await client.get("/api/v1/predictions/duration",
                                headers=auth_headers,)
    assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.asyncio
async def test_prediction_uses_completed_tasks(client, auth_headers):
    created = await client.post("/api/v1/tasks",
                                headers=auth_headers,
                                json={"title": "A"},)
    assert created.status_code == status.HTTP_201_CREATED

    task_id = created.json()["id"]

    completed = await client.patch(f"/api/v1/tasks/{task_id}/status",
                                   headers=auth_headers,
                                   json={"status": "completed"},)
    assert completed.status_code == status.HTTP_200_OK

    prediction = await client.get("/api/v1/predictions/duration",
                                  headers=auth_headers,)
    assert prediction.status_code == status.HTTP_200_OK
    assert prediction.json()["predicted_minutes"] >= 1
