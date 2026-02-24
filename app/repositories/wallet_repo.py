from typing import Any, Dict, List, Optional
from .base import BaseRepository


class WalletRepository(BaseRepository):
    def __init__(self, conn):
        self.conn = conn

    def get_balance(self, user_id: int) -> Optional[Dict[str, Any]]:
        cols = ["total_balance", "available_balance", "locked_balance"]
        row = self.conn.execute(
            f"SELECT {', '.join(cols)} FROM wallets WHERE user_id = ?",
            [user_id],
        ).fetchone()
        if not row:
            return None
        return {"total": row[0], "available": row[1], "locked": row[2]}

    def create_wallet(self, user_id: int, initial_balance: float = 0) -> None:
        self.conn.execute(
            "INSERT INTO wallets (user_id, total_balance, available_balance) VALUES (?, ?, ?)",
            [user_id, initial_balance, initial_balance],
        )

    def deposit(self, user_id: int, amount: float) -> None:
        self.conn.execute(
            """UPDATE wallets
               SET total_balance = total_balance + ?,
                   available_balance = available_balance + ?
               WHERE user_id = ?""",
            [amount, amount, user_id],
        )
        self.conn.execute(
            "INSERT INTO transactions (user_id, type, amount, status) VALUES (?, 'DEPOSIT', ?, 'COMPLETED')",
            [user_id, amount],
        )

    def withdraw(self, user_id: int, amount: float) -> None:
        self.conn.execute(
            """UPDATE wallets
               SET total_balance = total_balance - ?,
                   available_balance = available_balance - ?
               WHERE user_id = ?""",
            [amount, amount, user_id],
        )
        self.conn.execute(
            "INSERT INTO transactions (user_id, type, amount, status) VALUES (?, 'WITHDRAWAL', ?, 'COMPLETED')",
            [user_id, amount],
        )

    def get_transactions(self, user_id: int) -> List[Dict[str, Any]]:
        cols = ["id", "type", "amount", "status", "market_id", "created_at"]
        rows = self.conn.execute(
            f"SELECT {', '.join(cols)} FROM transactions WHERE user_id = ? ORDER BY created_at DESC",
            [user_id],
        ).fetchall()
        return self._rows_to_dicts(cols, rows)
