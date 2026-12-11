from fastapi import APIRouter
from app.api.routes import auth, categories, tasks, predictions

api_router = APIRouter()
api_router.include_router(auth.router,
                          prefix="/auth",
                          tags=["authentication"])
api_router.include_router(categories.router,
                          prefix="/categories",
                          tags=["categories"])
api_router.include_router(tasks.router,
                          prefix="/tasks",
                          tags=["tasks"])
api_router.include_router(predictions.router,
                          prefix="/predictions",
                          tags=["AI estimates"])
