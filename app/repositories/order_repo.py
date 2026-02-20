from typing import Any, Dict, List, Optional
from .base import BaseRepository


class OrderRepository(BaseRepository):
    def __init__(self, conn):
        self.conn = conn

    def create_order(
        self, user_id: int, market_id: int, outcome: str,
        amount: float, price: float, shares: float, status: str = "FILLED",
    ) -> int:
        row = self.conn.execute(
            """INSERT INTO orders (user_id, market_id, outcome, amount, price, shares, status)
               VALUES (?, ?, ?, ?, ?, ?, ?) RETURNING id""",
            [user_id, market_id, outcome, amount, price, shares, status],
        ).fetchone()
        return row[0]

    def get_positions(self, user_id: int) -> List[Dict[str, Any]]:
        cols = [
            "id", "market_id", "outcome", "shares", "avg_price",
            "status", "yes_price", "no_price",
        ]
        rows = self.conn.execute(
            """SELECT p.id, p.market_id, p.outcome, p.shares, p.avg_price,
                      p.status, m.yes_price, m.no_price
               FROM positions p
               JOIN markets m ON p.market_id = m.id
               WHERE p.user_id = ? AND p.status = 'OPEN'""",
            [user_id],
        ).fetchall()
        return self._rows_to_dicts(cols, rows)

    def get_user_market_interactions(self, user_id: int) -> List[int]:
        """Get market IDs the user has ordered on."""
        rows = self.conn.execute(
            "SELECT DISTINCT market_id FROM orders WHERE user_id = ?",
            [user_id],
        ).fetchall()
        return [r[0] for r in rows]
