from fastapi import APIRouter, Depends, Query
from typing import Optional

from app.models.schemas import ResponseSuccess, User as UserSchema
from app.routers.auth import get_current_user
from app.services import activity_service

router = APIRouter()


@router.get("/social", response_model=ResponseSuccess)
def get_social_feed(
    cursor: Optional[int] = Query(None),
    limit: int = Query(20, ge=1, le=100),
    current_user: UserSchema = Depends(get_current_user),
):
    data = activity_service.get_social_feed(current_user.id, cursor, limit)
    return ResponseSuccess(data=data)


@router.get("/me", response_model=ResponseSuccess)
def get_my_activity(
    cursor: Optional[int] = Query(None),
    limit: int = Query(20, ge=1, le=100),
    current_user: UserSchema = Depends(get_current_user),
):
    data = activity_service.get_my_activity(current_user.id, cursor, limit)
    return ResponseSuccess(data=data)


@router.get("/user/{user_id}", response_model=ResponseSuccess)
def get_user_activity(
    user_id: int,
    cursor: Optional[int] = Query(None),
    limit: int = Query(20, ge=1, le=100),
    current_user: UserSchema = Depends(get_current_user),
):
    data = activity_service.get_user_activity(user_id, cursor, limit)
    return ResponseSuccess(data=data)
