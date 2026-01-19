
from fastapi import APIRouter, Depends, HTTPException
from app.database import get_db
from app.models.schemas import Comment, CommentCreate, ResponseSuccess, ResponseError, User as UserSchema
from app.routers.auth import get_current_user

router = APIRouter()

@router.post("/", response_model=ResponseSuccess)
def post_comment(comment: CommentCreate, current_user: UserSchema = Depends(get_current_user)):
    with get_db() as conn:
        conn.execute(
            """INSERT INTO comments (market_id, user_id, message, parent_id)
               VALUES (?, ?, ?, ?)""",
            [comment.marketId, current_user.id, comment.message, comment.parentId]
        )
        return ResponseSuccess(data={"message": "Comment posted"})

@router.get("/{market_id}", response_model=ResponseSuccess)
def get_comments(market_id: int):
    with get_db() as conn:
        rows = conn.execute(
            """SELECT c.id, c.market_id, c.user_id, u.username, c.message, c.likes_count, c.created_at, c.parent_id
               FROM comments c
               JOIN users u ON c.user_id = u.id
               WHERE c.market_id = ?
               ORDER BY c.created_at ASC""",
            [market_id]
        ).fetchall()
        
        # Build threads
        comment_map = {}
        roots = []
        
        for r in rows:
            c = {
                "id": r[0], "market_id": r[1], "user_id": r[2], "username": r[3], 
                "message": r[4], "likes_count": r[5], "created_at": r[6], "replies": []
            }
            comment_map[r[0]] = c
            parent_id = r[7]
            if parent_id and parent_id in comment_map:
                comment_map[parent_id]["replies"].append(c)
            else:
                roots.append(c)
                
        return ResponseSuccess(data={"items": roots})

@router.delete("/{id}", response_model=ResponseSuccess)
def delete_comment(id: int, current_user: UserSchema = Depends(get_current_user)):
    with get_db() as conn:
        conn.execute("DELETE FROM comments WHERE id = ? AND user_id = ?", [id, current_user.id])
        return ResponseSuccess(data={"message": "Comment deleted"})
