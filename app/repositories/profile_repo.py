from typing import Any, Dict, List, Optional
from .base import BaseRepository

PROFILE_COLUMNS = [
    "id", "username", "display_name", "bio", "profile_image_url",
    "avatar", "is_active", "profile_visibility", "created_at",
]


class ProfileRepository(BaseRepository):
    def __init__(self, conn):
        self.conn = conn

    def get_profile(self, user_id: int) -> Optional[Dict[str, Any]]:
        row = self.conn.execute(
            f"SELECT {', '.join(PROFILE_COLUMNS)} FROM users WHERE id = ?",
            [user_id],
        ).fetchone()
        return self._row_to_dict(PROFILE_COLUMNS, row)

    def get_profile_by_username(self, username: str) -> Optional[Dict[str, Any]]:
        row = self.conn.execute(
            f"SELECT {', '.join(PROFILE_COLUMNS)} FROM users WHERE username = ?",
            [username],
        ).fetchone()
        return self._row_to_dict(PROFILE_COLUMNS, row)

    def update_profile(
        self,
        user_id: int,
        display_name: Optional[str] = None,
        bio: Optional[str] = None,
        profile_image_url: Optional[str] = None,
        profile_visibility: Optional[str] = None,
    ) -> None:
        sets = []
        params = []
        if display_name is not None:
            sets.append("display_name = ?")
            params.append(display_name)
        if bio is not None:
            sets.append("bio = ?")
            params.append(bio)
        if profile_image_url is not None:
            sets.append("profile_image_url = ?")
            params.append(profile_image_url)
        if profile_visibility is not None:
            sets.append("profile_visibility = ?")
            params.append(profile_visibility)
        if not sets:
            return
        params.append(user_id)
        self.conn.execute(
            f"UPDATE users SET {', '.join(sets)} WHERE id = ?",
            params,
        )

    def get_user_stats(self, user_id: int) -> Dict[str, Any]:
        # total_trades
        row = self.conn.execute(
            "SELECT COUNT(*) FROM orders WHERE user_id = ?", [user_id]
        ).fetchone()
        total_trades = row[0] if row else 0

        # win_rate and prediction_accuracy
        row = self.conn.execute(
            """SELECT
                COUNT(*) as total_resolved,
                SUM(CASE WHEN p.outcome = m.resolution_outcome THEN 1 ELSE 0 END) as wins
               FROM positions p
               JOIN markets m ON p.market_id = m.id
               WHERE p.user_id = ? AND m.is_resolved = TRUE""",
            [user_id],
        ).fetchone()
        total_resolved = row[0] if row else 0
        wins = row[1] if row else 0
        win_rate = (wins / total_resolved * 100) if total_resolved > 0 else 0.0

        # total_profit
        row = self.conn.execute(
            """SELECT COALESCE(SUM(
                CASE WHEN p.outcome = m.resolution_outcome
                     THEN p.shares * 1.0 - p.shares * p.avg_price
                     ELSE -p.shares * p.avg_price
                END
               ), 0)
               FROM positions p
               JOIN markets m ON p.market_id = m.id
               WHERE p.user_id = ? AND m.is_resolved = TRUE""",
            [user_id],
        ).fetchone()
        total_profit = row[0] if row else 0.0

        return {
            "total_trades": total_trades,
            "win_rate": round(win_rate, 2),
            "total_profit": round(total_profit, 2),
            "prediction_accuracy": round(win_rate, 2),
        }

    def search_users(
        self, query: str, limit: int = 20, offset: int = 0
    ) -> List[Dict[str, Any]]:
        cols = ["id", "username", "display_name", "profile_image_url", "avatar"]
        rows = self.conn.execute(
            f"""SELECT {', '.join(cols)} FROM users
                WHERE (username ILIKE ? OR display_name ILIKE ?)
                  AND (profile_visibility = 'public' OR profile_visibility IS NULL)
                LIMIT ? OFFSET ?""",
            [f"%{query}%", f"%{query}%", limit, offset],
        ).fetchall()
        return self._rows_to_dicts(cols, rows)
