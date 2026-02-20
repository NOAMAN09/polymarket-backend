from fastapi import APIRouter, Depends

from app.database import get_db
from app.models.schemas import SwipeBatchRequest, ResponseSuccess, User as UserSchema
from app.routers.auth import get_current_user
from app.repositories.swipe_repo import SwipeRepository
from app.services import recommendation_service

router = APIRouter()

@router.post("/swipes", response_model=ResponseSuccess)
def batch_persist_swipes(
    request: SwipeBatchRequest,
    current_user: UserSchema = Depends(get_current_user),
):
    with get_db() as conn:
        repo = SwipeRepository(conn)
        count = repo.batch_insert(
            current_user.id,
            [{"market_id": e.market_id, "direction": e.direction} for e in request.events],
        )
    return ResponseSuccess(data={"persisted": count})

@router.get("/", response_model=ResponseSuccess)
def get_recommendations(
    limit: int = 20,
    current_user: UserSchema = Depends(get_current_user),
):
    data = recommendation_service.get_recommendations(current_user.id, limit)
    return ResponseSuccess(data=data)

@router.delete("/cache", response_model=ResponseSuccess)
def clear_cache(current_user: UserSchema = Depends(get_current_user)):
    recommendation_service.invalidate_cache(current_user.id)
    return ResponseSuccess(data={"message": "Recommendation cache cleared"})
