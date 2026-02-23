from typing import Any, Dict, List, Optional
from app.database import get_db
from app.repositories.activity_repo import ActivityRepository
from app.repositories.follow_repo import FollowRepository
from app.repositories.block_repo import BlockRepository


def log_activity(
    user_id: int,
    activity_type: str,
    entity_type: Optional[str] = None,
    entity_id: Optional[int] = None,
    metadata: Optional[dict] = None,
) -> None:
    try:
        with get_db() as conn:
            repo = ActivityRepository(conn)
            repo.create(user_id, activity_type, entity_type, entity_id, metadata)
    except Exception:
        pass  # Activity logging should never break the main flow


def get_my_activity(
    user_id: int, cursor: Optional[int] = None, limit: int = 20
) -> Dict[str, Any]:
    with get_db() as conn:
        repo = ActivityRepository(conn)
        items = repo.get_user_activities(user_id, cursor, limit)
    has_more = len(items) > limit
    if has_more:
        items = items[:limit]
    next_cursor = items[-1]["id"] if items else None
    return {"items": items, "next_cursor": next_cursor, "has_more": has_more}


def get_social_feed(
    user_id: int, cursor: Optional[int] = None, limit: int = 20
) -> Dict[str, Any]:
    with get_db() as conn:
        follow_repo = FollowRepository(conn)
        following_ids = follow_repo.get_following_ids(user_id)
        block_repo = BlockRepository(conn)
        blocked_ids = block_repo.get_blocked_ids(user_id)
        repo = ActivityRepository(conn)
        items = repo.get_social_feed(
            user_id, following_ids, cursor, limit, blocked_ids
        )
    has_more = len(items) > limit
    if has_more:
        items = items[:limit]
    next_cursor = items[-1]["id"] if items else None
    return {"items": items, "next_cursor": next_cursor, "has_more": has_more}


def get_user_activity(
    user_id: int, cursor: Optional[int] = None, limit: int = 20
) -> Dict[str, Any]:
    return get_my_activity(user_id, cursor, limit)
