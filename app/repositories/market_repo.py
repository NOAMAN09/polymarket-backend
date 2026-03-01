from typing import Any, Dict, List, Optional
from .base import BaseRepository

MARKET_COLUMNS = [
    "id", "title", "description", "category", "yes_price", "no_price",
    "volume", "liquidity", "start_date", "end_date", "is_verified",
    "is_resolved", "resolution_outcome", "creator_id",
]


class MarketRepository(BaseRepository):
    def __init__(self, conn):
        self.conn = conn

    def list_markets(
        self,
        page: int = 1,
        limit: int = 20,
        category: Optional[str] = None,
        search: Optional[str] = None,
        sort_by: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        offset = (page - 1) * limit
        query = f"SELECT {', '.join(MARKET_COLUMNS)} FROM markets"
        params: list = []

        filters = []
        if category:
            filters.append("category = ?")
            params.append(category)
        if search:
            filters.append("title ILIKE ?")
            params.append(f"%{search}%")

        if filters:
            query += " WHERE " + " AND ".join(filters)

        if sort_by == "volume":
            query += " ORDER BY volume DESC"
        elif sort_by == "newest":
            query += " ORDER BY id DESC"
        elif sort_by == "ending_soon":
            query += " ORDER BY end_date ASC"

        query += " LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        rows = self.conn.execute(query, params).fetchall()
        return self._rows_to_dicts(MARKET_COLUMNS, rows)

    def count_markets(
        self,
        category: Optional[str] = None,
        search: Optional[str] = None,
    ) -> int:
        query = "SELECT COUNT(*) FROM markets"
        params: list = []
        filters = []
        if category:
            filters.append("category = ?")
            params.append(category)
        if search:
            filters.append("title ILIKE ?")
            params.append(f"%{search}%")
        if filters:
            query += " WHERE " + " AND ".join(filters)
        row = self.conn.execute(query, params).fetchone()
        return row[0]

    def find_by_id(self, market_id: int) -> Optional[Dict[str, Any]]:
        row = self.conn.execute(
            f"SELECT {', '.join(MARKET_COLUMNS)} FROM markets WHERE id = ?",
            [market_id],
        ).fetchone()
        return self._row_to_dict(MARKET_COLUMNS, row)

    def create(
        self, title: str, description: Optional[str], category: str,
        start_date=None, end_date=None, creator_id: Optional[int] = None,
    ) -> int:
        row = self.conn.execute(
            """INSERT INTO markets (title, description, category, start_date, end_date, creator_id)
               VALUES (?, ?, ?, ?, ?, ?) RETURNING id""",
            [title, description, category, start_date, end_date, creator_id],
        ).fetchone()
        return row[0]

    def exists_by_title(self, title: str) -> bool:
        row = self.conn.execute(
            "SELECT id FROM markets WHERE title = ?", [title]
        ).fetchone()
        return row is not None

    def upsert_from_dflow(
        self, title: str, description: str, category: str = "DFlow"
    ) -> bool:
        """Insert market from DFlow if not exists. Returns True if inserted."""
        if self.exists_by_title(title):
            return False
        self.conn.execute(
            """INSERT INTO markets (title, description, category, yes_price, no_price, volume,
                                    start_date, end_date, is_verified)
               VALUES (?, ?, ?, 0.5, 0.5, 0, CURRENT_TIMESTAMP,
                       CURRENT_TIMESTAMP + INTERVAL 30 DAY, TRUE)""",
            [title, description, category],
        )
        return True

    def get_unresolved_market_ids(self) -> List[int]:
        rows = self.conn.execute(
            "SELECT id FROM markets WHERE is_resolved = FALSE"
        ).fetchall()
        return [r[0] for r in rows]

    def get_trending(self, limit: int = 20) -> List[Dict[str, Any]]:
        rows = self.conn.execute(
            f"SELECT {', '.join(MARKET_COLUMNS)} FROM markets ORDER BY volume DESC LIMIT ?",
            [limit],
        ).fetchall()
        return self._rows_to_dicts(MARKET_COLUMNS, rows)

    def get_user_favorites(self, user_id: int) -> List[Dict[str, Any]]:
        rows = self.conn.execute(
            f"""SELECT {', '.join('m.' + c for c in MARKET_COLUMNS)}
                FROM favorites f JOIN markets m ON f.market_id = m.id
                WHERE f.user_id = ?
                ORDER BY f.id DESC""",
            [user_id],
        ).fetchall()
        return self._rows_to_dicts(MARKET_COLUMNS, rows)

    def add_favorite(self, user_id: int, market_id: int) -> bool:
        existing = self.conn.execute(
            "SELECT id FROM favorites WHERE user_id = ? AND market_id = ?",
            [user_id, market_id],
        ).fetchone()
        if existing:
            return False
        self.conn.execute(
            "INSERT INTO favorites (user_id, market_id) VALUES (?, ?)",
            [user_id, market_id],
        )
        return True

    def remove_favorite(self, user_id: int, market_id: int) -> None:
        self.conn.execute(
            "DELETE FROM favorites WHERE user_id = ? AND market_id = ?",
            [user_id, market_id],
        )

    def get_price_history(self, market_id: int) -> List[Dict[str, Any]]:
        cols = ["id", "market_id", "yes_price", "no_price", "timestamp"]
        rows = self.conn.execute(
            """SELECT id, market_id, yes_price, no_price, timestamp
               FROM market_price_history WHERE market_id = ?
               ORDER BY timestamp ASC""",
            [market_id],
        ).fetchall()
        return self._rows_to_dicts(cols, rows)

    def get_market_engagement(self) -> List[Dict[str, Any]]:
        """Get markets with engagement metrics for recommendation scoring."""
        rows = self.conn.execute("""
            SELECT m.id, m.category, m.volume,
                   COALESCE(fav.fav_count, 0) as favorite_count,
                   COALESCE(cmt.comment_count, 0) as comment_count
            FROM markets m
            LEFT JOIN (
                SELECT market_id, COUNT(*) as fav_count FROM favorites GROUP BY market_id
            ) fav ON m.id = fav.market_id
            LEFT JOIN (
                SELECT market_id, COUNT(*) as comment_count FROM comments GROUP BY market_id
            ) cmt ON m.id = cmt.market_id
            WHERE m.is_resolved = FALSE
        """).fetchall()
        cols = ["id", "category", "volume", "favorite_count", "comment_count"]
        return self._rows_to_dicts(cols, rows)
