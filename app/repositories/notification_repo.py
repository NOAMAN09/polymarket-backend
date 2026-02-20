from typing import Any, Dict, List
from .base import BaseRepository


class NotificationRepository(BaseRepository):
    def __init__(self, conn):
        self.conn = conn

    def list_for_user(self, user_id: int) -> List[Dict[str, Any]]:
        cols = ["id", "type", "title", "message", "read", "data", "created_at"]
        rows = self.conn.execute(
            """SELECT id, type, title, message, is_read, data, created_at
               FROM notifications WHERE user_id = ?
               ORDER BY created_at DESC""",
            [user_id],
        ).fetchall()
        return self._rows_to_dicts(cols, rows)

    def mark_read(self, notification_id: int, user_id: int) -> None:
        self.conn.execute(
            "UPDATE notifications SET is_read = TRUE WHERE id = ? AND user_id = ?",
            [notification_id, user_id],
        )

    def mark_all_read(self, user_id: int) -> None:
        self.conn.execute(
            "UPDATE notifications SET is_read = TRUE WHERE user_id = ?",
            [user_id],
        )
