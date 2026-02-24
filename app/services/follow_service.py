from typing import Any, Dict, List, Optional
from app.core.exceptions import NotFoundError, ValidationError, DuplicateError
from app.database import get_db
from app.repositories.follow_repo import FollowRepository
from app.repositories.user_repo import UserRepository
from app.repositories.block_repo import BlockRepository
from app.repositories.notification_repo import NotificationRepository


def follow_user(follower_id: int, following_id: int) -> Dict[str, Any]:
    if follower_id == following_id:
        raise ValidationError("Cannot follow yourself")
    with get_db() as conn:
        user_repo = UserRepository(conn)
        target = user_repo.find_by_id(following_id)
        if not target:
            raise NotFoundError("User not found")

        block_repo = BlockRepository(conn)
        if block_repo.is_blocked_either_direction(follower_id, following_id):
            raise ValidationError("Cannot follow this user")

        follow_repo = FollowRepository(conn)
        if follow_repo.is_following(follower_id, following_id):
            raise DuplicateError("Already following this user")

        follow_repo.follow(follower_id, following_id)

        # Create notification
        follower = user_repo.find_by_id(follower_id)
        notif_repo = NotificationRepository(conn)
        notif_repo.conn.execute(
            """INSERT INTO notifications (user_id, type, title, message, data)
               VALUES (?, 'follow', 'New Follower', ?, ?)""",
            [
                following_id,
                f"{follower['username']} started following you",
                f'{{"follower_id": {follower_id}}}',
            ],
        )

        # Log activity
        from app.repositories.activity_repo import ActivityRepository
        activity_repo = ActivityRepository(conn)
        activity_repo.create(
            follower_id, "followed_user", "user", following_id,
            {"username": target["username"]},
        )

    return {"message": "Followed successfully"}


def unfollow_user(follower_id: int, following_id: int) -> Dict[str, Any]:
    with get_db() as conn:
        follow_repo = FollowRepository(conn)
        if not follow_repo.is_following(follower_id, following_id):
            raise NotFoundError("Not following this user")
        follow_repo.unfollow(follower_id, following_id)
    return {"message": "Unfollowed successfully"}


def get_followers(
    user_id: int, limit: int = 20, offset: int = 0
) -> Dict[str, Any]:
    with get_db() as conn:
        follow_repo = FollowRepository(conn)
        followers = follow_repo.get_followers(user_id, limit, offset)
        # Annotate is_mutual
        for f in followers:
            f["is_mutual"] = follow_repo.is_following(user_id, f["id"])
    return {"items": followers}


def get_following(
    user_id: int, limit: int = 20, offset: int = 0
) -> Dict[str, Any]:
    with get_db() as conn:
        follow_repo = FollowRepository(conn)
        following = follow_repo.get_following(user_id, limit, offset)
        # Annotate is_mutual
        for f in following:
            f["is_mutual"] = follow_repo.is_following(f["id"], user_id)
    return {"items": following}


def get_mutual_follows(user_id: int) -> Dict[str, Any]:
    with get_db() as conn:
        follow_repo = FollowRepository(conn)
        mutuals = follow_repo.get_mutual_follows(user_id)
    return {"items": mutuals}


def get_suggestions(user_id: int, limit: int = 10) -> Dict[str, Any]:
    with get_db() as conn:
        follow_repo = FollowRepository(conn)
        suggestions = follow_repo.get_follow_suggestions(user_id, limit)
        for s in suggestions:
            s["reason"] = "Trades in similar categories"
    return {"items": suggestions}
