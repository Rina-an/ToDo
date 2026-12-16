from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.category import Category
from app.models.user import User
from app.schemas.category import CategoryCreate, CategoryRead, CategoryUpdate

router = APIRouter()


@router.post("", response_model=CategoryRead, status_code=201)
async def create_category(payload: CategoryCreate,
                          db: AsyncSession = Depends(get_db),
                          user: User = Depends(get_current_user)):
    category = Category(name=payload.name.strip(), owner_id=user.id)
    db.add(category)
    try:
        await db.commit()
    except Exception:
        await db.rollback()
        raise HTTPException(status_code=409,
                            detail="Такая категория уже существует")
    await db.refresh(category)
    return category


@router.get("", response_model=list[CategoryRead])
async def list_categories(db: AsyncSession = Depends(get_db),
                          user: User = Depends(get_current_user)):
    result = await db.execute(select(Category).where(
        Category.owner_id == user.id).order_by(Category.name))
    return result.scalars().all()


@router.patch("/{category_id}", response_model=CategoryRead)
async def update_category(category_id: int,
                          payload: CategoryUpdate,
                          db: AsyncSession = Depends(get_db),
                          user: User = Depends(get_current_user)):
    category = await db.scalar(select(Category).where(
        Category.id == category_id,
        Category.owner_id == user.id))
    if category is None:
        raise HTTPException(status_code=404, detail="Категория не найдена.")
    category.name = payload.name.strip()
    try:
        await db.commit()
    except Exception:
        await db.rollback()
        raise HTTPException(status_code=409,
                            detail="Такая категория уже существует.")
    await db.refresh(category)
    return category


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_category(category_id: int,
                          db: AsyncSession = Depends(get_db),
                          user: User = Depends(get_current_user)):
    category = await db.scalar(select(Category).where(
        Category.id == category_id,
        Category.owner_id == user.id))
    if category is None:
        raise HTTPException(status_code=404, detail="Категория не найдена.")
    await db.delete(category)
    await db.commit()
