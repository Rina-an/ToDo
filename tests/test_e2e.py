import pytest
from fastapi import status


@pytest.mark.asyncio
async def test_end_to_end_user_journey(client):
    """E2E: register -> login -> category -> task -> complete -> list."""

    register = await client.post("/api/v1/auth/register",
                                 json={"first_name": "Ivan",
                                       "last_name": "Ivanov",
                                       "username": "e2e_user",
                                       "password": "e2e-password-123",
                                       },)
    assert register.status_code == status.HTTP_201_CREATED

    login = await client.post("/api/v1/auth/login",
                              json={"username": "e2e_user",
                                    "password": "e2e-password-123",
                                    },)
    assert login.status_code == status.HTTP_200_OK

    headers = {
        "Authorization": f"Bearer {login.json()['access_token']}",
    }

    category = await client.post("/api/v1/categories",
                                 headers=headers,
                                 json={"name": "Personal"},)
    assert category.status_code == status.HTTP_201_CREATED

    task = await client.post("/api/v1/tasks",
                             headers=headers,
                             json={"title": "Finish the project",
                                   "category_id": category.json()["id"],
                                   "priority": "urgent",
                                   },)
    assert task.status_code == status.HTTP_201_CREATED

    task_id = task.json()["id"]

    complete = await client.patch(f"/api/v1/tasks/{task_id}/status",
                                  headers=headers,
                                  json={"status": "completed"},)
    assert complete.status_code == status.HTTP_200_OK
    assert complete.json()["status"] == "completed"

    listing = await client.get("/api/v1/tasks",
                               headers=headers,
                               params={"status": "completed"},)
    assert listing.status_code == status.HTTP_200_OK
    assert listing.json()["total"] == 1
