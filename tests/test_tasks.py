import pytest
from fastapi import status


@pytest.mark.asyncio
async def test_task_crud_filters_and_status(client, auth_headers):
    category = await client.post("/api/v1/categories",
                                 json={"name": "Study"},
                                 headers=auth_headers,)
    assert category.status_code == status.HTTP_201_CREATED

    category_id = category.json()["id"]

    created = await client.post("/api/v1/tasks",
                                headers=auth_headers,
                                json={"title": "Learn async SQLAlchemy",
                                      "category_id": category_id,
                                      "priority": "high",
                                      },)
    assert created.status_code == status.HTTP_201_CREATED

    task_id = created.json()["id"]

    retrieved = await client.get(f"/api/v1/tasks/{task_id}",
                                 headers=auth_headers,)
    assert retrieved.status_code == status.HTTP_200_OK

    changed = await client.patch(f"/api/v1/tasks/{task_id}",
                                 headers=auth_headers,
                                 json={"title": "Learn FastAPI"},)
    assert changed.status_code == status.HTTP_200_OK
    assert changed.json()["title"] == "Learn FastAPI"

    completed = await client.patch(f"/api/v1/tasks/{task_id}/status",
                                   headers=auth_headers,
                                   json={"status": "completed"},)
    assert completed.status_code == status.HTTP_200_OK
    assert completed.json()["status"] == "completed"

    listing = await client.get("/api/v1/tasks",
                               headers=auth_headers,
                               params={"status": "completed",
                                       "category_id": category_id,
                                       "page": 1,
                                       "size": 10,
                                       },)
    assert listing.status_code == status.HTTP_200_OK
    assert listing.json()["total"] == 1

    deleted = await client.delete(f"/api/v1/tasks/{task_id}",
                                  headers=auth_headers,)
    assert deleted.status_code == status.HTTP_204_NO_CONTENT

    not_found = await client.get(f"/api/v1/tasks/{task_id}",
                                 headers=auth_headers,)
    assert not_found.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.asyncio
async def test_task_validation_and_user_isolation(client, auth_headers):
    invalid = await client.post("/api/v1/tasks",
                                headers=auth_headers,
                                json={"title": ""},)
    assert invalid.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    missing_category = await client.post("/api/v1/tasks",
                                         headers=auth_headers,
                                         json={"title": "Nope",
                                               "category_id": 9999,
                                               },)
    assert missing_category.status_code == (
        status.HTTP_422_UNPROCESSABLE_CONTENT)

    unauthorized = await client.get("/api/v1/tasks")
    assert unauthorized.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.asyncio
async def test_category_crud(client, auth_headers):
    created = await client.post("/api/v1/categories",
                                headers=auth_headers,
                                json={"name": "Work"},)
    assert created.status_code == status.HTTP_201_CREATED

    category_id = created.json()["id"]

    listing = await client.get("/api/v1/categories",
                               headers=auth_headers,)
    assert listing.status_code == status.HTTP_200_OK

    updated = await client.patch(f"/api/v1/categories/{category_id}",
                                 headers=auth_headers,
                                 json={"name": "Office"},)
    assert updated.status_code == status.HTTP_200_OK
    assert updated.json()["name"] == "Office"

    deleted = await client.delete(f"/api/v1/categories/{category_id}",
                                  headers=auth_headers,)
    assert deleted.status_code == status.HTTP_204_NO_CONTENT
