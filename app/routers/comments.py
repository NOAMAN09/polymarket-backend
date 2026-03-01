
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
        comment_id = repo.create(comment.marketId, current_user.id, comment.message, comment.parentId)
        created = repo.get_by_id(comment_id)
    return ResponseSuccess(data=created)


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


@router.post("/{comment_id}/like", response_model=ResponseSuccess)
def like_comment(comment_id: int, current_user: UserSchema = Depends(get_current_user)):
    with get_db() as conn:
        repo = CommentRepository(conn)
        liked = repo.toggle_like(comment_id, current_user.id)
        comment = repo.get_by_id(comment_id)
        likes = comment["likes_count"] if comment else 0
    return ResponseSuccess(data={"liked": liked, "likes": likes})
