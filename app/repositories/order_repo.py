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

    def get_position_by_id(self, position_id: int, user_id: int) -> Optional[Dict[str, Any]]:
        cols = [
            "id", "market_id", "outcome", "shares", "avg_price",
            "status", "yes_price", "no_price",
        ]
        row = self.conn.execute(
            """SELECT p.id, p.market_id, p.outcome, p.shares, p.avg_price,
                      p.status, m.yes_price, m.no_price
               FROM positions p
               JOIN markets m ON p.market_id = m.id
               WHERE p.id = ? AND p.user_id = ?""",
            [position_id, user_id],
        ).fetchone()
        return self._row_to_dict(cols, row)

    def get_user_position_for_market(self, user_id: int, market_id: int) -> Optional[Dict[str, Any]]:
        cols = ["id", "market_id", "outcome", "shares", "avg_price", "status"]
        row = self.conn.execute(
            """SELECT id, market_id, outcome, shares, avg_price, status
               FROM positions
               WHERE user_id = ? AND market_id = ? AND status = 'OPEN'""",
            [user_id, market_id],
        ).fetchone()
        return self._row_to_dict(cols, row)

    def get_user_orders(
        self, user_id: int, page: int = 1, limit: int = 20
    ) -> List[Dict[str, Any]]:
        offset = (page - 1) * limit
        cols = ["id", "market_id", "outcome", "amount", "price", "shares", "status", "created_at"]
        rows = self.conn.execute(
            """SELECT id, market_id, outcome, amount, price, shares, status, created_at
               FROM orders WHERE user_id = ?
               ORDER BY id DESC LIMIT ? OFFSET ?""",
            [user_id, limit, offset],
        ).fetchall()
        return self._rows_to_dicts(cols, rows)

    def count_user_orders(self, user_id: int) -> int:
        row = self.conn.execute(
            "SELECT COUNT(*) FROM orders WHERE user_id = ?", [user_id]
        ).fetchone()
        return row[0]

    def get_order_by_id(self, order_id: int, user_id: int) -> Optional[Dict[str, Any]]:
        cols = ["id", "market_id", "outcome", "amount", "price", "shares", "status", "created_at"]
        row = self.conn.execute(
            """SELECT id, market_id, outcome, amount, price, shares, status, created_at
               FROM orders WHERE id = ? AND user_id = ?""",
            [order_id, user_id],
        ).fetchone()
        return self._row_to_dict(cols, row)

    def update_order_status(self, order_id: int, status: str) -> None:
        self.conn.execute(
            "UPDATE orders SET status = ? WHERE id = ?", [status, order_id]
        )

    def close_position(self, position_id: int) -> Optional[Dict[str, Any]]:
        cols = ["id", "market_id", "outcome", "shares", "avg_price", "status", "user_id"]
        row = self.conn.execute(
            """SELECT id, market_id, outcome, shares, avg_price, status, user_id
               FROM positions WHERE id = ?""",
            [position_id],
        ).fetchone()
        if not row:
            return None
        position = self._row_to_dict(cols, row)
        self.conn.execute(
            "UPDATE positions SET status = 'CLOSED' WHERE id = ?", [position_id]
        )
        return position

    def get_user_market_interactions(self, user_id: int) -> List[int]:
        """Get market IDs the user has ordered on."""
        rows = self.conn.execute(
            "SELECT DISTINCT market_id FROM orders WHERE user_id = ?",
            [user_id],
        ).fetchall()
        return [r[0] for r in rows]
