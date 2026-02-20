from typing import Any, Dict, Optional
from .base import BaseRepository

USER_COLUMNS = [
    "id", "email", "username", "password_hash", "wallet_address",
    "avatar", "privy_did", "privy_wallet_id", "is_active", "created_at",
]


class UserRepository(BaseRepository):
    def __init__(self, conn):
        self.conn = conn

    def find_by_id(self, user_id: int) -> Optional[Dict[str, Any]]:
        row = self.conn.execute(
            f"SELECT {', '.join(USER_COLUMNS)} FROM users WHERE id = ?",
            [user_id],
        ).fetchone()
        return self._row_to_dict(USER_COLUMNS, row)

    def find_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        row = self.conn.execute(
            f"SELECT {', '.join(USER_COLUMNS)} FROM users WHERE email = ?",
            [email],
        ).fetchone()
        return self._row_to_dict(USER_COLUMNS, row)

    def find_by_username(self, username: str) -> Optional[Dict[str, Any]]:
        row = self.conn.execute(
            f"SELECT {', '.join(USER_COLUMNS)} FROM users WHERE username = ?",
            [username],
        ).fetchone()
        return self._row_to_dict(USER_COLUMNS, row)

    def find_by_privy_did(self, privy_did: str) -> Optional[Dict[str, Any]]:
        row = self.conn.execute(
            f"SELECT {', '.join(USER_COLUMNS)} FROM users WHERE privy_did = ?",
            [privy_did],
        ).fetchone()
        return self._row_to_dict(USER_COLUMNS, row)

    def exists_by_email_or_username(self, email: str, username: str) -> bool:
        row = self.conn.execute(
            "SELECT id FROM users WHERE email = ? OR username = ?",
            [email, username],
        ).fetchone()
        return row is not None

    def exists_by_username(self, username: str) -> bool:
        row = self.conn.execute(
            "SELECT id FROM users WHERE username = ?", [username]
        ).fetchone()
        return row is not None

    def create(
        self,
        email: Optional[str],
        username: str,
        password_hash: str,
        privy_did: Optional[str] = None,
    ) -> int:
        row = self.conn.execute(
            """INSERT INTO users (email, username, password_hash, privy_did)
               VALUES (?, ?, ?, ?) RETURNING id""",
            [email, username, password_hash, privy_did],
        ).fetchone()
        return row[0]

    def update_wallet_address(self, user_id: int, address: str) -> None:
        self.conn.execute(
            "UPDATE users SET wallet_address = ? WHERE id = ?",
            [address, user_id],
        )

    def update_privy_wallet_id(self, user_id: int, wallet_id: str) -> None:
        self.conn.execute(
            "UPDATE users SET privy_wallet_id = ? WHERE id = ?",
            [wallet_id, user_id],
        )

    def get_privy_wallet_id(self, user_id: int) -> Optional[str]:
        row = self.conn.execute(
            "SELECT privy_wallet_id FROM users WHERE id = ?", [user_id]
        ).fetchone()
        return row[0] if row else None

    # --- Signer methods ---
    def add_signer(
        self, user_id: int, public_key: str, signer_type: str, permissions: Optional[str]
    ) -> int:
        row = self.conn.execute(
            """INSERT INTO signers (user_id, public_key, type, permissions, status)
               VALUES (?, ?, ?, ?, 'ACTIVE') RETURNING id""",
            [user_id, public_key, signer_type, permissions],
        ).fetchone()
        return row[0]

    def find_signer(self, user_id: int, public_key: str) -> Optional[Dict]:
        row = self.conn.execute(
            "SELECT id FROM signers WHERE public_key = ? AND user_id = ?",
            [public_key, user_id],
        ).fetchone()
        if row:
            return {"id": row[0]}
        return None

    def list_signers(self, user_id: int):
        cols = ["id", "public_key", "type", "permissions", "status", "created_at"]
        rows = self.conn.execute(
            f"SELECT {', '.join(cols)} FROM signers WHERE user_id = ?",
            [user_id],
        ).fetchall()
        return self._rows_to_dicts(cols, rows)
