from datetime import datetime, timezone
from math import ceil

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.category import Category
from app.models.task import Task, TaskPriority, TaskStatus
from app.models.user import User
from app.schemas.task import (TaskCreate,
                              TaskPage,
                              TaskRead,
                              TaskStatusUpdate,
                              TaskUpdate)
from app.services.events import publish_event

router = APIRouter()


async def _owned_task(task_id: int, user_id: int, db: AsyncSession) -> Task:
    task = await db.scalar(select(Task).where(Task.id == task_id,
                                              Task.owner_id == user_id))
    if task is None:
        raise HTTPException(status_code=404,
                            detail="Задача не найдена")
    return task


async def _validate_category(category_id: int | None,
                             user_id: int, db: AsyncSession) -> None:
    if category_id is not None:
        category = await db.scalar(select(Category).where(
            Category.id == category_id, Category.owner_id == user_id
        ))
        if category is None:
            raise HTTPException(status_code=422, detail="Такой категории нет")


@router.post("", response_model=TaskRead, status_code=status.HTTP_201_CREATED)
async def create_task(payload: TaskCreate, db: AsyncSession = Depends(get_db),
                      user: User = Depends(get_current_user)):
    await _validate_category(payload.category_id, user.id, db)
    task = Task(**payload.model_dump(), owner_id=user.id)
    db.add(task)
    await db.commit()
    await db.refresh(task)
    await publish_event("task.created", {"task_id": task.id,
                                         "user_id": user.id})
    return task


@router.get("", response_model=TaskPage)
async def list_tasks(
    status_filter: TaskStatus | None = Query(default=None, alias="status"),
    category_id: int | None = Query(default=None, gt=0),
    priority: TaskPriority | None = None,
    sort_by: str = Query(default="created_at",
                         pattern="^(created_at|due_at|priority|title)$"),
    sort_order: str = Query(default="desc", pattern="^(asc|desc)$"),
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)
):
    filters = [Task.owner_id == user.id]
    if status_filter:
        filters.append(Task.status == status_filter)
    if category_id is not None:
        filters.append(Task.category_id == category_id)
    if priority:
        filters.append(Task.priority == priority)

    total = await db.scalar(select(func.count(Task.id)).where(*filters)) or 0
    sort_column = getattr(Task, sort_by)
    ordering = sort_column.asc() if sort_order == "asc" else sort_column.desc()
    result = await db.execute(
        select(Task).where(*filters).order_by(ordering, Task.id.desc())
        .offset((page - 1) * size).limit(size)
    )
    return TaskPage(items=result.scalars().all(), total=total, page=page,
                    size=size, pages=ceil(total / size) if total else 0)


@router.get("/{task_id}", response_model=TaskRead)
async def get_task(task_id: int, db: AsyncSession = Depends(get_db),
                   user: User = Depends(get_current_user)):
    return await _owned_task(task_id, user.id, db)


@router.patch("/{task_id}", response_model=TaskRead)
async def update_task(task_id: int, payload: TaskUpdate,
                      db: AsyncSession = Depends(get_db),
                      user: User = Depends(get_current_user)):
    task = await _owned_task(task_id, user.id, db)
    data = payload.model_dump(exclude_unset=True)
    if "category_id" in data:
        await _validate_category(data["category_id"], user.id, db)
    for field, value in data.items():
        setattr(task, field, value)
    await db.commit()
    await db.refresh(task)
    await publish_event("task.updated", {"task_id": task.id,
                                         "user_id": user.id})
    return task


@router.patch("/{task_id}/status", response_model=TaskRead)
async def update_task_status(task_id: int, payload: TaskStatusUpdate,
                             db: AsyncSession = Depends(get_db),
                             user: User = Depends(get_current_user)):
    task = await _owned_task(task_id, user.id, db)
    now = datetime.now(timezone.utc)
    if payload.status == TaskStatus.in_progress and task.started_at is None:
        task.started_at = now
    if payload.status == TaskStatus.completed:
        if task.started_at is None:
            task.started_at = task.created_at
        task.completed_at = now
    elif task.status == TaskStatus.completed:
        task.completed_at = None
    task.status = payload.status
    await db.commit()
    await db.refresh(task)
    await publish_event("task.status_changed", {"task_id": task.id,
                                                "status": task.status.value})
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(task_id: int, db: AsyncSession = Depends(get_db),
                      user: User = Depends(get_current_user)):
    task = await _owned_task(task_id, user.id, db)
    await db.delete(task)
    await db.commit()
    await publish_event("task.deleted", {"task_id": task_id,
                                         "user_id": user.id})
