from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.security import (create_access_token,
                               create_refresh_token,
                               decode_token,
                               hash_password,
                               verify_password)
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import (ChangePasswordRequest,
                              LoginRequest,
                              RefreshRequest,
                              TokenPair,
                              UserCreate,
                              UserRead)

router = APIRouter()


@router.post("/register",
             response_model=UserRead,
             status_code=status.HTTP_201_CREATED)
async def register(payload: UserCreate, db: AsyncSession = Depends(get_db)):
    existing = await db.execute(select(User).where(
        User.username == payload.username))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409,
                            detail="Этот юзернейм уже занят")
    user = User(first_name=payload.first_name,
                last_name=payload.last_name,
                username=payload.username,
                password_hash=hash_password(payload.password))
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


@router.post("/login", response_model=TokenPair)
async def login(payload: LoginRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(
        User.username == payload.username))
    user = result.scalar_one_or_none()
    if user is None or not verify_password(payload.password,
                                           user.password_hash):
        raise HTTPException(status_code=401,
                            detail="Неверный пароль или юзернейм")
    return TokenPair(
        access_token=create_access_token(str(user.id)),
        refresh_token=create_refresh_token(str(user.id))
    )


@router.post("/refresh", response_model=TokenPair)
async def refresh_tokens(payload: RefreshRequest,
                         db: AsyncSession = Depends(get_db)):
    user_id = decode_token(payload.refresh_token, "refresh")
    if user_id is None:
        raise HTTPException(status_code=401,
                            detail="Невалидный refresh token")
    result = await db.execute(select(User).where(User.id == int(user_id)))
    if result.scalar_one_or_none() is None:
        raise HTTPException(status_code=401, detail="Такого юзера нет")
    return TokenPair(
        access_token=create_access_token(user_id),
        refresh_token=create_refresh_token(user_id)
    )


@router.get("/me", response_model=UserRead)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.post("/change-password", status_code=204)
async def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    if not verify_password(payload.current_password,
                           current_user.password_hash):
        raise HTTPException(status_code=400,
                            detail="Неверный пароль")
    current_user.password_hash = hash_password(payload.new_password)
    await db.commit()
