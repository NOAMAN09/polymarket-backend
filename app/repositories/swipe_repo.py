from typing import Any, Dict, List
from .base import BaseRepository


class SwipeRepository(BaseRepository):
    def __init__(self, conn):
        self.conn = conn

    def batch_insert(self, user_id: int, events: List[Dict[str, Any]]) -> int:
        """Insert multiple swipe events. Returns count inserted."""
        count = 0
        for event in events:
            self.conn.execute(
                "INSERT INTO swipe_events (user_id, market_id, direction) VALUES (?, ?, ?)",
                [user_id, event["market_id"], event["direction"]],
            )
            count += 1
        return count

    def get_user_swipes(self, user_id: int) -> List[Dict[str, Any]]:
        cols = ["id", "market_id", "direction", "created_at"]
        rows = self.conn.execute(
            f"SELECT {', '.join(cols)} FROM swipe_events WHERE user_id = ? ORDER BY created_at DESC",
            [user_id],
        ).fetchall()
        return self._rows_to_dicts(cols, rows)

    def get_category_affinity(self, user_id: int) -> Dict[str, float]:
        """Get category affinity scores from swipe yes + orders + favorites."""
        rows = self.conn.execute("""
            SELECT m.category, COUNT(*) as cnt
            FROM swipe_events se
            JOIN markets m ON se.market_id = m.id
            WHERE se.user_id = ? AND se.direction = 'yes'
            GROUP BY m.category
        """, [user_id]).fetchall()

        # Add order-based affinity
        order_rows = self.conn.execute("""
            SELECT m.category, COUNT(*) as cnt
            FROM orders o
            JOIN markets m ON o.market_id = m.id
            WHERE o.user_id = ?
            GROUP BY m.category
        """, [user_id]).fetchall()

        # Add favorite-based affinity
        fav_rows = self.conn.execute("""
            SELECT m.category, COUNT(*) as cnt
            FROM favorites f
            JOIN markets m ON f.market_id = m.id
            WHERE f.user_id = ?
            GROUP BY m.category
        """, [user_id]).fetchall()

        affinity: Dict[str, float] = {}
        for cat, cnt in rows:
            if cat:
                affinity[cat] = affinity.get(cat, 0) + cnt
        for cat, cnt in order_rows:
            if cat:
                affinity[cat] = affinity.get(cat, 0) + cnt * 2  # Orders weighted higher
        for cat, cnt in fav_rows:
            if cat:
                affinity[cat] = affinity.get(cat, 0) + cnt * 1.5

        # Normalize
        total = sum(affinity.values()) if affinity else 1
        return {cat: score / total for cat, score in affinity.items()}

    def get_user_interaction_count(self, user_id: int) -> int:
        """Total interactions (swipes + orders + favorites)."""
        row = self.conn.execute("""
            SELECT
                (SELECT COUNT(*) FROM swipe_events WHERE user_id = ?) +
                (SELECT COUNT(*) FROM orders WHERE user_id = ?) +
                (SELECT COUNT(*) FROM favorites WHERE user_id = ?)
        """, [user_id, user_id, user_id]).fetchone()
        return row[0] if row else 0

    def get_user_engaged_market_ids(self, user_id: int) -> List[int]:
        """All market IDs user has interacted with (orders, favorites, yes-swipes)."""
        rows = self.conn.execute("""
            SELECT DISTINCT market_id FROM (
                SELECT market_id FROM orders WHERE user_id = ?
                UNION
                SELECT market_id FROM favorites WHERE user_id = ?
                UNION
                SELECT market_id FROM swipe_events WHERE user_id = ? AND direction = 'yes'
            )
        """, [user_id, user_id, user_id]).fetchall()
        return [r[0] for r in rows]

    def get_all_user_interactions(self) -> Dict[int, List[int]]:
        """Get all user->market interactions for collaborative filtering."""
        rows = self.conn.execute("""
            SELECT user_id, market_id FROM (
                SELECT user_id, market_id FROM orders
                UNION
                SELECT user_id, market_id FROM favorites
                UNION
                SELECT user_id, market_id FROM swipe_events WHERE direction = 'yes'
            )
        """).fetchall()

        interactions: Dict[int, List[int]] = {}
        for user_id, market_id in rows:
            interactions.setdefault(user_id, []).append(market_id)
        return interactions
