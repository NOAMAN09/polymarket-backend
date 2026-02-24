
from fastapi import APIRouter, Depends

from app.database import get_db
from app.models.schemas import CommentCreate, ResponseSuccess, User as UserSchema
from app.routers.auth import get_current_user
from app.repositories.comment_repo import CommentRepository

router = APIRouter()

@router.post("/", response_model=ResponseSuccess)
def post_comment(comment: CommentCreate, current_user: UserSchema = Depends(get_current_user)):
    with get_db() as conn:
        repo = CommentRepository(conn)
        repo.create(comment.marketId, current_user.id, comment.message, comment.parentId)
    return ResponseSuccess(data={"message": "Comment posted"})

@router.get("/{market_id}", response_model=ResponseSuccess)
def get_comments(market_id: int):
    with get_db() as conn:
        repo = CommentRepository(conn)
        items = repo.get_by_market(market_id)
    return ResponseSuccess(data={"items": items})

@router.delete("/{id}", response_model=ResponseSuccess)
def delete_comment(id: int, current_user: UserSchema = Depends(get_current_user)):
    with get_db() as conn:
        repo = CommentRepository(conn)
        repo.delete(id, current_user.id)
    return ResponseSuccess(data={"message": "Comment deleted"})
