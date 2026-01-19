
from fastapi import APIRouter, Depends
from app.database import get_db
from app.models.schemas import ResponseSuccess, User as UserSchema
from app.routers.auth import get_current_user

router = APIRouter()

@router.get("/", response_model=ResponseSuccess)
def get_notifications(current_user: UserSchema = Depends(get_current_user)):
    with get_db() as conn:
        rows = conn.execute(
            "SELECT id, type, title, message, is_read, data, created_at FROM notifications WHERE user_id = ? ORDER BY created_at DESC", 
            [current_user.id]
        ).fetchall()
        
        columns = ['id', 'type', 'title', 'message', 'read', 'data', 'created_at']
        items = [dict(zip(columns, row)) for row in rows]
        return ResponseSuccess(data={"items": items})

@router.patch("/{id}/read", response_model=ResponseSuccess)
def mark_read(id: int, current_user: UserSchema = Depends(get_current_user)):
    with get_db() as conn:
        conn.execute("UPDATE notifications SET is_read = TRUE WHERE id = ? AND user_id = ?", [id, current_user.id])
        return ResponseSuccess(data={"message": "Marked as read"})

@router.patch("/read-all", response_model=ResponseSuccess)
def mark_all_read(current_user: UserSchema = Depends(get_current_user)):
    with get_db() as conn:
        conn.execute("UPDATE notifications SET is_read = TRUE WHERE user_id = ?", [current_user.id])
        return ResponseSuccess(data={"message": "All marked as read"})
