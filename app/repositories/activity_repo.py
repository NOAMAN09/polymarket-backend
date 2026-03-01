import json
from typing import Any, Dict, List, Optional
from .base import BaseRepository

ACTIVITY_COLUMNS = [
    "id", "user_id", "activity_type", "entity_type", "entity_id",
    "metadata", "created_at",
]


class ActivityRepository(BaseRepository):
    def __init__(self, conn):
        self.conn = conn

    def create(
        self,
        user_id: int,
        activity_type: str,
        entity_type: Optional[str] = None,
        entity_id: Optional[int] = None,
        metadata: Optional[dict] = None,
    ) -> int:
        meta_json = json.dumps(metadata) if metadata else None
        row = self.conn.execute(
            """INSERT INTO activities (user_id, activity_type, entity_type, entity_id, metadata)
               VALUES (?, ?, ?, ?, ?) RETURNING id""",
            [user_id, activity_type, entity_type, entity_id, meta_json],
        ).fetchone()
        return row[0]

    def get_market_activities(
        self, market_id: int, limit: int = 20
    ) -> List[Dict[str, Any]]:
        cols = ACTIVITY_COLUMNS + ["username"]
        rows = self.conn.execute(
            """SELECT a.id, a.user_id, a.activity_type, a.entity_type, a.entity_id,
                      a.metadata, a.created_at, u.username
               FROM activities a
               JOIN users u ON a.user_id = u.id
               WHERE a.entity_type = 'market' AND a.entity_id = ?
               ORDER BY a.id DESC LIMIT ?""",
            [market_id, limit],
        ).fetchall()
        return self._rows_to_dicts(cols, rows)

    def get_user_activities(
        self, user_id: int, cursor: Optional[int] = None, limit: int = 20
    ) -> List[Dict[str, Any]]:
        cols = ACTIVITY_COLUMNS + ["username"]
        query = """SELECT a.id, a.user_id, a.activity_type, a.entity_type, a.entity_id,
                          a.metadata, a.created_at, u.username
                   FROM activities a
                   JOIN users u ON a.user_id = u.id
                   WHERE a.user_id = ?"""
        params: list = [user_id]
        if cursor:
            query += " AND a.id < ?"
            params.append(cursor)
        query += " ORDER BY a.id DESC LIMIT ?"
        params.append(limit + 1)
        rows = self.conn.execute(query, params).fetchall()
        return self._rows_to_dicts(cols, rows)

    def get_social_feed(
        self,
        user_id: int,
        following_ids: List[int],
        cursor: Optional[int] = None,
        limit: int = 20,
        blocked_ids: Optional[List[int]] = None,
    ) -> List[Dict[str, Any]]:
        if not following_ids:
            return []
        cols = ACTIVITY_COLUMNS + ["username"]
        placeholders = ", ".join(["?"] * len(following_ids))
        query = f"""SELECT a.id, a.user_id, a.activity_type, a.entity_type, a.entity_id,
                           a.metadata, a.created_at, u.username
                    FROM activities a
                    JOIN users u ON a.user_id = u.id
                    WHERE a.user_id IN ({placeholders})"""
        params: list = list(following_ids)
        if blocked_ids:
            block_placeholders = ", ".join(["?"] * len(blocked_ids))
            query += f" AND a.user_id NOT IN ({block_placeholders})"
            params.extend(blocked_ids)
        if cursor:
            query += " AND a.id < ?"
            params.append(cursor)
        query += " ORDER BY a.id DESC LIMIT ?"
        params.append(limit + 1)
        rows = self.conn.execute(query, params).fetchall()
        return self._rows_to_dicts(cols, rows)
