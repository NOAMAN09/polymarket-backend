
from fastapi import APIRouter, Depends

from app.database import get_db
from app.models.schemas import ResponseSuccess, User as UserSchema
from app.routers.auth import get_current_user
from app.repositories.notification_repo import NotificationRepository

router = APIRouter()


@router.get("/", response_model=ResponseSuccess)
def get_notifications(current_user: UserSchema = Depends(get_current_user)):
    with get_db() as conn:
        repo = NotificationRepository(conn)
        items = repo.list_for_user(current_user.id)
    return ResponseSuccess(data={"items": items})


@router.get("/unread-count", response_model=ResponseSuccess)
def get_unread_count(current_user: UserSchema = Depends(get_current_user)):
    with get_db() as conn:
        repo = NotificationRepository(conn)
        count = repo.get_unread_count(current_user.id)
    return ResponseSuccess(data={"count": count})


@router.patch("/read-all", response_model=ResponseSuccess)
def mark_all_read(current_user: UserSchema = Depends(get_current_user)):
    with get_db() as conn:
        repo = NotificationRepository(conn)
        repo.mark_all_read(current_user.id)
    return ResponseSuccess(data={"message": "All marked as read"})


@router.patch("/{id}/read", response_model=ResponseSuccess)
def mark_read(id: int, current_user: UserSchema = Depends(get_current_user)):
    with get_db() as conn:
        repo = NotificationRepository(conn)
        repo.mark_read(id, current_user.id)
    return ResponseSuccess(data={"message": "Marked as read"})


@router.delete("/{id}", response_model=ResponseSuccess)
def delete_notification(id: int, current_user: UserSchema = Depends(get_current_user)):
    with get_db() as conn:
        repo = NotificationRepository(conn)
        repo.delete(id, current_user.id)
    return ResponseSuccess(data={"message": "Notification deleted"})
