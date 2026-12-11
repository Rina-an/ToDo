from datetime import timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.task import Task, TaskStatus
from app.models.user import User
from app.schemas.prediction import DurationPrediction

router = APIRouter()


@router.get("/duration", response_model=DurationPrediction)
async def predict_duration(
    category_id: int | None = Query(default=None, gt=0),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user)
):
    """Estimate duration from the user's own completed-task history.

    Uses a median to reduce the influence of unusually long or short tasks.
    """
    query = select(Task).where(
        Task.owner_id == user.id,
        Task.status == TaskStatus.completed,
        Task.completed_at.is_not(None),
    )
    if category_id is not None:
        query = query.where(Task.category_id == category_id)
    result = await db.execute(query)
    durations = []
    for task in result.scalars().all():
        start = task.started_at or task.created_at
        end = task.completed_at
        if start and end:
            minutes = (end - start).total_seconds() / 60
            if 0 < minutes <= 60 * 24 * 30:
                durations.append(minutes)

    if not durations:
        raise HTTPException(
            status_code=404,
            detail="Not enough completed-task history to make a prediction"
        )
    durations.sort()
    middle = len(durations) // 2
    median = durations[middle] if len(durations) % 2 else (durations[middle - 1] + durations[middle]) / 2
    return DurationPrediction(
        predicted_minutes=max(1, round(median)),
        samples_used=len(durations),
        method="median of the user's completed-task durations",
        note="This is a statistical baseline, not a trained machine-learning model."
    )
