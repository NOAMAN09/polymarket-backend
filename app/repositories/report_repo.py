from typing import Any, Dict, List, Optional
from .base import BaseRepository

REPORT_COLUMNS = [
    "id", "reporter_id", "reported_user_id", "content_type", "content_id",
    "reason", "description", "status", "resolved_by", "resolved_at", "created_at",
]


class ReportRepository(BaseRepository):
    def __init__(self, conn):
        self.conn = conn

    def create(
        self,
        reporter_id: int,
        content_type: str,
        content_id: int,
        reason: str,
        description: Optional[str] = None,
        reported_user_id: Optional[int] = None,
    ) -> int:
        row = self.conn.execute(
            """INSERT INTO reports
               (reporter_id, reported_user_id, content_type, content_id, reason, description)
               VALUES (?, ?, ?, ?, ?, ?) RETURNING id""",
            [reporter_id, reported_user_id, content_type, content_id, reason, description],
        ).fetchone()
        return row[0]

    def list_pending(self, limit: int = 20, offset: int = 0) -> List[Dict[str, Any]]:
        rows = self.conn.execute(
            f"""SELECT {', '.join(REPORT_COLUMNS)} FROM reports
                WHERE status = 'pending'
                ORDER BY created_at DESC
                LIMIT ? OFFSET ?""",
            [limit, offset],
        ).fetchall()
        return self._rows_to_dicts(REPORT_COLUMNS, rows)

    def find_by_id(self, report_id: int) -> Optional[Dict[str, Any]]:
        row = self.conn.execute(
            f"SELECT {', '.join(REPORT_COLUMNS)} FROM reports WHERE id = ?",
            [report_id],
        ).fetchone()
        return self._row_to_dict(REPORT_COLUMNS, row)

    def resolve(self, report_id: int, resolved_by: int) -> None:
        self.conn.execute(
            "UPDATE reports SET status = 'resolved', resolved_by = ?, resolved_at = CURRENT_TIMESTAMP WHERE id = ?",
            [resolved_by, report_id],
        )

    def dismiss(self, report_id: int, resolved_by: int) -> None:
        self.conn.execute(
            "UPDATE reports SET status = 'dismissed', resolved_by = ?, resolved_at = CURRENT_TIMESTAMP WHERE id = ?",
            [resolved_by, report_id],
        )
