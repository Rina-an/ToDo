import pytest
from fastapi import status


@pytest.mark.asyncio
async def test_register_login_me_and_refresh(client):
    registered = await client.post("/api/v1/auth/register",
                                   json={"first_name": "Ivan",
                                         "last_name": "Ivanov",
                                         "username": "ivan",
                                         "password": "very-strong-password",
                                         },)
    assert registered.status_code == status.HTTP_201_CREATED
    assert "password" not in registered.json()
    login = await client.post("/api/v1/auth/login",
                              json={"username": "ivan",
                                    "password": "very-strong-password",
                                    },)
    assert login.status_code == status.HTTP_200_OK
    tokens = login.json()
    me = await client.get("/api/v1/auth/me",
                          headers={"Authorization":
                                   f"Bearer {tokens['access_token']}",
                                   },)
    assert me.status_code == status.HTTP_200_OK
    assert me.json()["username"] == "ivan"
    refreshed = await client.post("/api/v1/auth/refresh",
                                  json={"refresh_token":
                                        tokens["refresh_token"]},
                                  )
    assert refreshed.status_code == status.HTTP_200_OK


@pytest.mark.asyncio
async def test_duplicate_user_and_bad_login(client):
    payload = {"first_name": "A",
               "last_name": "B",
               "username": "same",
               "password": "password123",
               }
    response = await client.post("/api/v1/auth/register",
                                 json=payload,)
    assert response.status_code == status.HTTP_201_CREATED
    response = await client.post("/api/v1/auth/register",
                                 json=payload,)
    assert response.status_code == status.HTTP_409_CONFLICT
    response = await client.post("/api/v1/auth/login",
                                 json={"username": "same",
                                       "password": "wrong-pass",
                                       },)
    assert response.status_code == status.HTTP_401_UNAUTHORIZED
