from fastapi import APIRouter, Depends, Query
from typing import Optional

from app.models.schemas import ProfileUpdate, ResponseSuccess, User as UserSchema
from app.routers.auth import get_current_user
from app.services import profile_service

router = APIRouter()


@router.get("/me", response_model=ResponseSuccess)
def get_my_profile(current_user: UserSchema = Depends(get_current_user)):
    data = profile_service.get_profile(current_user.id, current_user.id)
    return ResponseSuccess(data=data)


@router.patch("/me", response_model=ResponseSuccess)
def update_my_profile(
    updates: ProfileUpdate,
    current_user: UserSchema = Depends(get_current_user),
):
    data = profile_service.update_profile(
        current_user.id, updates.model_dump(exclude_unset=True)
    )
    return ResponseSuccess(data=data)


@router.get("/search", response_model=ResponseSuccess)
def search_users(
    q: str = Query(..., min_length=1),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    data = profile_service.search_users(q, limit, offset)
    return ResponseSuccess(data=data)


@router.get("/{user_id}", response_model=ResponseSuccess)
def get_user_profile(
    user_id: int,
    current_user: UserSchema = Depends(get_current_user),
):
    data = profile_service.get_profile(user_id, current_user.id)
    return ResponseSuccess(data=data)


@router.get("/username/{username}", response_model=ResponseSuccess)
def get_profile_by_username(
    username: str,
    current_user: UserSchema = Depends(get_current_user),
):
    data = profile_service.get_profile_by_username(username, current_user.id)
    return ResponseSuccess(data=data)
