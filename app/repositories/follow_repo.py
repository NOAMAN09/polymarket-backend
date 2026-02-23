from typing import Any, Dict, List, Optional
from .base import BaseRepository


class FollowRepository(BaseRepository):
    def __init__(self, conn):
        self.conn = conn

    def follow(self, follower_id: int, following_id: int) -> int:
        row = self.conn.execute(
            """INSERT INTO follows (follower_id, following_id)
               VALUES (?, ?) RETURNING id""",
            [follower_id, following_id],
        ).fetchone()
        return row[0]

    def unfollow(self, follower_id: int, following_id: int) -> None:
        self.conn.execute(
            "DELETE FROM follows WHERE follower_id = ? AND following_id = ?",
            [follower_id, following_id],
        )

    def is_following(self, follower_id: int, following_id: int) -> bool:
        row = self.conn.execute(
            "SELECT id FROM follows WHERE follower_id = ? AND following_id = ?",
            [follower_id, following_id],
        ).fetchone()
        return row is not None

    def get_followers_count(self, user_id: int) -> int:
        row = self.conn.execute(
            "SELECT COUNT(*) FROM follows WHERE following_id = ?", [user_id]
        ).fetchone()
        return row[0] if row else 0

    def get_following_count(self, user_id: int) -> int:
        row = self.conn.execute(
            "SELECT COUNT(*) FROM follows WHERE follower_id = ?", [user_id]
        ).fetchone()
        return row[0] if row else 0

    def get_followers(
        self, user_id: int, limit: int = 20, offset: int = 0
    ) -> List[Dict[str, Any]]:
        cols = ["id", "username", "display_name", "profile_image_url", "avatar", "is_active", "follow_created_at"]
        rows = self.conn.execute(
            """SELECT u.id, u.username, u.display_name, u.profile_image_url,
                      u.avatar, u.is_active, f.created_at
               FROM follows f
               JOIN users u ON f.follower_id = u.id
               WHERE f.following_id = ?
               ORDER BY f.created_at DESC
               LIMIT ? OFFSET ?""",
            [user_id, limit, offset],
        ).fetchall()
        return self._rows_to_dicts(cols, rows)

    def get_following(
        self, user_id: int, limit: int = 20, offset: int = 0
    ) -> List[Dict[str, Any]]:
        cols = ["id", "username", "display_name", "profile_image_url", "avatar", "is_active", "follow_created_at"]
        rows = self.conn.execute(
            """SELECT u.id, u.username, u.display_name, u.profile_image_url,
                      u.avatar, u.is_active, f.created_at
               FROM follows f
               JOIN users u ON f.following_id = u.id
               WHERE f.follower_id = ?
               ORDER BY f.created_at DESC
               LIMIT ? OFFSET ?""",
            [user_id, limit, offset],
        ).fetchall()
        return self._rows_to_dicts(cols, rows)

    def get_mutual_follows(self, user_id: int) -> List[Dict[str, Any]]:
        cols = ["id", "username", "display_name", "profile_image_url", "avatar"]
        rows = self.conn.execute(
            """SELECT u.id, u.username, u.display_name, u.profile_image_url, u.avatar
               FROM follows f1
               JOIN follows f2 ON f1.following_id = f2.follower_id
                              AND f1.follower_id = f2.following_id
               JOIN users u ON f1.following_id = u.id
               WHERE f1.follower_id = ?""",
            [user_id],
        ).fetchall()
        return self._rows_to_dicts(cols, rows)

    def get_following_ids(self, user_id: int) -> List[int]:
        rows = self.conn.execute(
            "SELECT following_id FROM follows WHERE follower_id = ?",
            [user_id],
        ).fetchall()
        return [r[0] for r in rows]

    def get_follow_suggestions(self, user_id: int, limit: int = 10) -> List[Dict[str, Any]]:
        cols = ["id", "username", "display_name", "profile_image_url", "avatar", "similarity_score"]
        rows = self.conn.execute(
            """WITH my_categories AS (
                SELECT DISTINCT m.category
                FROM orders o
                JOIN markets m ON o.market_id = m.id
                WHERE o.user_id = ?
               ),
               candidate_users AS (
                SELECT o.user_id, COUNT(DISTINCT m.category) as overlap
                FROM orders o
                JOIN markets m ON o.market_id = m.id
                WHERE m.category IN (SELECT category FROM my_categories)
                  AND o.user_id != ?
                  AND o.user_id NOT IN (SELECT following_id FROM follows WHERE follower_id = ?)
                  AND o.user_id NOT IN (SELECT blocked_id FROM user_blocks WHERE blocker_id = ?)
                GROUP BY o.user_id
                ORDER BY overlap DESC
                LIMIT ?
               )
               SELECT u.id, u.username, u.display_name, u.profile_image_url,
                      u.avatar, c.overlap
               FROM candidate_users c
               JOIN users u ON c.user_id = u.id""",
            [user_id, user_id, user_id, user_id, limit],
        ).fetchall()
        return self._rows_to_dicts(cols, rows)
