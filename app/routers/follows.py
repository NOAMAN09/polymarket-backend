from fastapi import APIRouter, Depends, Query

from app.models.schemas import ResponseSuccess, User as UserSchema
from app.routers.auth import get_current_user
from app.services import follow_service

router = APIRouter()


@router.post("/{user_id}", response_model=ResponseSuccess)
def follow_user(
    user_id: int,
    current_user: UserSchema = Depends(get_current_user),
):
    data = follow_service.follow_user(current_user.id, user_id)
    return ResponseSuccess(data=data)


@router.delete("/{user_id}", response_model=ResponseSuccess)
def unfollow_user(
    user_id: int,
    current_user: UserSchema = Depends(get_current_user),
):
    data = follow_service.unfollow_user(current_user.id, user_id)
    return ResponseSuccess(data=data)


@router.get("/followers/{user_id}", response_model=ResponseSuccess)
def get_followers(
    user_id: int,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    data = follow_service.get_followers(user_id, limit, offset)
    return ResponseSuccess(data=data)


@router.get("/following/{user_id}", response_model=ResponseSuccess)
def get_following(
    user_id: int,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    data = follow_service.get_following(user_id, limit, offset)
    return ResponseSuccess(data=data)


@router.get("/mutuals", response_model=ResponseSuccess)
def get_mutual_follows(current_user: UserSchema = Depends(get_current_user)):
    data = follow_service.get_mutual_follows(current_user.id)
    return ResponseSuccess(data=data)


@router.get("/suggestions", response_model=ResponseSuccess)
def get_suggestions(
    limit: int = Query(10, ge=1, le=50),
    current_user: UserSchema = Depends(get_current_user),
):
    data = follow_service.get_suggestions(current_user.id, limit)
    return ResponseSuccess(data=data)
