from typing import Any, Dict, List, Optional
from .base import BaseRepository


class CommentRepository(BaseRepository):
    def __init__(self, conn):
        self.conn = conn

    def create(self, market_id: int, user_id: int, message: str, parent_id=None) -> int:
        row = self.conn.execute(
            """INSERT INTO comments (market_id, user_id, message, parent_id)
               VALUES (?, ?, ?, ?) RETURNING id""",
            [market_id, user_id, message, parent_id],
        ).fetchone()
        return row[0]

    def get_by_id(self, comment_id: int) -> Optional[Dict[str, Any]]:
        row = self.conn.execute(
            """SELECT c.id, c.market_id, c.user_id, u.username, c.message,
                      c.likes_count, c.created_at
               FROM comments c
               JOIN users u ON c.user_id = u.id
               WHERE c.id = ?""",
            [comment_id],
        ).fetchone()
        if not row:
            return None
        return {
            "id": row[0], "market_id": row[1], "user_id": row[2],
            "username": row[3], "message": row[4], "likes_count": row[5],
            "created_at": row[6], "replies": [],
        }

    def get_by_market(self, market_id: int) -> List[Dict[str, Any]]:
        rows = self.conn.execute(
            """SELECT c.id, c.market_id, c.user_id, u.username, c.message,
                      c.likes_count, c.created_at, c.parent_id
               FROM comments c
               JOIN users u ON c.user_id = u.id
               WHERE c.market_id = ?
               ORDER BY c.created_at ASC""",
            [market_id],
        ).fetchall()

        # Build threads
        comment_map: Dict[int, Dict] = {}
        roots: List[Dict] = []

        for r in rows:
            c = {
                "id": r[0], "market_id": r[1], "user_id": r[2],
                "username": r[3], "message": r[4], "likes_count": r[5],
                "created_at": r[6], "replies": [],
            }
            comment_map[r[0]] = c
            parent_id = r[7]
            if parent_id and parent_id in comment_map:
                comment_map[parent_id]["replies"].append(c)
            else:
                roots.append(c)

        return roots

    def delete(self, comment_id: int, user_id: int) -> None:
        self.conn.execute(
            "DELETE FROM comments WHERE id = ? AND user_id = ?",
            [comment_id, user_id],
        )

    def toggle_like(self, comment_id: int, user_id: int) -> bool:
        """Toggle like. Returns True if liked, False if unliked."""
        existing = self.conn.execute(
            "SELECT id FROM comment_likes WHERE comment_id = ? AND user_id = ?",
            [comment_id, user_id],
        ).fetchone()

        if existing:
            self.conn.execute(
                "DELETE FROM comment_likes WHERE comment_id = ? AND user_id = ?",
                [comment_id, user_id],
            )
            self.conn.execute(
                "UPDATE comments SET likes_count = likes_count - 1 WHERE id = ?",
                [comment_id],
            )
            return False
        else:
            self.conn.execute(
                "INSERT INTO comment_likes (comment_id, user_id) VALUES (?, ?)",
                [comment_id, user_id],
            )
            self.conn.execute(
                "UPDATE comments SET likes_count = likes_count + 1 WHERE id = ?",
                [comment_id],
            )
            return True
