from typing import Any, Dict, List
from .base import BaseRepository


class BlockRepository(BaseRepository):
    def __init__(self, conn):
        self.conn = conn

    def block(self, blocker_id: int, blocked_id: int) -> int:
        row = self.conn.execute(
            """INSERT INTO user_blocks (blocker_id, blocked_id)
               VALUES (?, ?) RETURNING id""",
            [blocker_id, blocked_id],
        ).fetchone()
        return row[0]

    def unblock(self, blocker_id: int, blocked_id: int) -> None:
        self.conn.execute(
            "DELETE FROM user_blocks WHERE blocker_id = ? AND blocked_id = ?",
            [blocker_id, blocked_id],
        )

    def is_blocked(self, blocker_id: int, blocked_id: int) -> bool:
        row = self.conn.execute(
            "SELECT id FROM user_blocks WHERE blocker_id = ? AND blocked_id = ?",
            [blocker_id, blocked_id],
        ).fetchone()
        return row is not None

    def is_blocked_either_direction(self, user_a: int, user_b: int) -> bool:
        row = self.conn.execute(
            """SELECT id FROM user_blocks
               WHERE (blocker_id = ? AND blocked_id = ?)
                  OR (blocker_id = ? AND blocked_id = ?)""",
            [user_a, user_b, user_b, user_a],
        ).fetchone()
        return row is not None

    def get_blocked_ids(self, user_id: int) -> List[int]:
        rows = self.conn.execute(
            "SELECT blocked_id FROM user_blocks WHERE blocker_id = ?",
            [user_id],
        ).fetchall()
        return [r[0] for r in rows]

    def get_blocked_users(self, user_id: int) -> List[Dict[str, Any]]:
        cols = ["id", "username", "display_name", "avatar", "profile_image_url"]
        rows = self.conn.execute(
            """SELECT u.id, u.username, u.display_name, u.avatar, u.profile_image_url
               FROM user_blocks b
               JOIN users u ON b.blocked_id = u.id
               WHERE b.blocker_id = ?
               ORDER BY b.created_at DESC""",
            [user_id],
        ).fetchall()
        return self._rows_to_dicts(cols, rows)
