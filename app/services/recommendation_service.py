import math
import json
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from app.core.logging import logger
from app.database import get_db
from app.repositories.market_repo import MarketRepository
from app.repositories.swipe_repo import SwipeRepository

CONTENT_WEIGHT = 0.3
COLLAB_WEIGHT = 0.3
POPULARITY_WEIGHT = 0.4
COLD_START_THRESHOLD = 5
CACHE_TTL_MINUTES = 15


def _normalize_scores(scores: Dict[int, float]) -> Dict[int, float]:
    """Normalize scores to 0-1 range."""
    if not scores:
        return scores
    max_score = max(scores.values())
    min_score = min(scores.values())
    if max_score == min_score:
        return {k: 0.5 for k in scores}
    return {k: (v - min_score) / (max_score - min_score) for k, v in scores.items()}


def _content_based_scores(
    category_affinity: Dict[str, float],
    markets: List[Dict[str, Any]],
    engaged_ids: List[int],
) -> Dict[int, float]:
    """Score markets based on user category affinity."""
    scores: Dict[int, float] = {}
    for m in markets:
        if m["id"] in engaged_ids:
            continue
        cat = m.get("category", "")
        scores[m["id"]] = category_affinity.get(cat, 0.0)
    return _normalize_scores(scores)


def _collaborative_scores(
    user_id: int,
    engaged_ids: List[int],
    all_interactions: Dict[int, List[int]],
    unresolved_ids: set,
) -> Dict[int, float]:
    """Score via Jaccard similarity with other users."""
    user_set = set(engaged_ids)
    if not user_set:
        return {}

    similarities: List[tuple] = []
    for other_id, other_markets in all_interactions.items():
        if other_id == user_id:
            continue
        other_set = set(other_markets)
        intersection = len(user_set & other_set)
        union = len(user_set | other_set)
        if union > 0:
            similarities.append((other_id, intersection / union))

    # Top 50 similar users
    similarities.sort(key=lambda x: x[1], reverse=True)
    top_users = similarities[:50]

    scores: Dict[int, float] = {}
    for other_id, sim in top_users:
        for market_id in all_interactions[other_id]:
            if market_id not in user_set and market_id in unresolved_ids:
                scores[market_id] = scores.get(market_id, 0) + sim

    return _normalize_scores(scores)


def _popularity_scores(markets: List[Dict[str, Any]]) -> Dict[int, float]:
    """Score markets by popularity: log(volume)*0.5 + fav_count*0.3 + comment_count*0.2"""
    scores: Dict[int, float] = {}
    for m in markets:
        volume = max(m.get("volume", 0), 1)
        fav = m.get("favorite_count", 0)
        comment = m.get("comment_count", 0)
        scores[m["id"]] = math.log(volume) * 0.5 + fav * 0.3 + comment * 0.2
    return _normalize_scores(scores)


def get_recommendations(
    user_id: int, limit: int = 20
) -> Dict[str, Any]:
    with get_db() as conn:
        swipe_repo = SwipeRepository(conn)
        market_repo = MarketRepository(conn)

        # Check cache
        cache_row = conn.execute(
            """SELECT market_ids, scores, created_at FROM recommendation_cache
               WHERE user_id = ? ORDER BY created_at DESC LIMIT 1""",
            [user_id],
        ).fetchone()

        if cache_row:
            created_at = cache_row[2]
            if isinstance(created_at, str):
                created_at = datetime.fromisoformat(created_at)
            if datetime.utcnow() - created_at < timedelta(minutes=CACHE_TTL_MINUTES):
                cached_ids = json.loads(cache_row[0]) if isinstance(cache_row[0], str) else cache_row[0]
                cached_scores = json.loads(cache_row[1]) if isinstance(cache_row[1], str) else cache_row[1]
                # Fetch full market data for cached IDs
                result = []
                for mid in cached_ids[:limit]:
                    m = market_repo.find_by_id(mid)
                    if m:
                        m["recommendation_score"] = cached_scores.get(str(mid), 0)
                        result.append(m)
                return {"markets": result, "strategy": "cached"}

        interaction_count = swipe_repo.get_user_interaction_count(user_id)

        # Get all market engagement data
        market_engagement = market_repo.get_market_engagement()

        # Cold start: popularity only
        if interaction_count < COLD_START_THRESHOLD:
            pop_scores = _popularity_scores(market_engagement)
            ranked = sorted(pop_scores.items(), key=lambda x: x[1], reverse=True)[:limit]
            result = []
            for mid, score in ranked:
                m = market_repo.find_by_id(mid)
                if m:
                    m["recommendation_score"] = round(score, 4)
                    result.append(m)
            _save_cache(conn, user_id, [mid for mid, _ in ranked],
                        {str(mid): round(s, 4) for mid, s in ranked})
            return {"markets": result, "strategy": "cold_start_popularity"}

        # Hybrid scoring
        engaged_ids = swipe_repo.get_user_engaged_market_ids(user_id)
        category_affinity = swipe_repo.get_category_affinity(user_id)
        all_interactions = swipe_repo.get_all_user_interactions()
        unresolved_ids = set(market_repo.get_unresolved_market_ids())

        content_scores = _content_based_scores(category_affinity, market_engagement, engaged_ids)
        collab_scores = _collaborative_scores(user_id, engaged_ids, all_interactions, unresolved_ids)
        pop_scores = _popularity_scores(market_engagement)

        # Combine
        all_market_ids = set(content_scores.keys()) | set(collab_scores.keys()) | set(pop_scores.keys())
        final_scores: Dict[int, float] = {}
        for mid in all_market_ids:
            score = (
                content_scores.get(mid, 0) * CONTENT_WEIGHT
                + collab_scores.get(mid, 0) * COLLAB_WEIGHT
                + pop_scores.get(mid, 0) * POPULARITY_WEIGHT
            )
            final_scores[mid] = score

        ranked = sorted(final_scores.items(), key=lambda x: x[1], reverse=True)[:limit]
        result = []
        for mid, score in ranked:
            m = market_repo.find_by_id(mid)
            if m:
                m["recommendation_score"] = round(score, 4)
                result.append(m)

        _save_cache(conn, user_id, [mid for mid, _ in ranked],
                    {str(mid): round(s, 4) for mid, s in ranked})

    return {"markets": result, "strategy": "hybrid"}


def invalidate_cache(user_id: int) -> None:
    with get_db() as conn:
        conn.execute("DELETE FROM recommendation_cache WHERE user_id = ?", [user_id])


def _save_cache(conn, user_id: int, market_ids: List[int], scores: Dict[str, float]):
    conn.execute(
        "INSERT INTO recommendation_cache (user_id, market_ids, scores) VALUES (?, ?, ?)",
        [user_id, json.dumps(market_ids), json.dumps(scores)],
    )
