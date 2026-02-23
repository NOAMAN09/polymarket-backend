from typing import Any, Dict, List, Optional
from app.core.exceptions import NotFoundError, ForbiddenError, ValidationError
from app.database import get_db
from app.repositories.profile_repo import ProfileRepository
from app.repositories.block_repo import BlockRepository
from app.repositories.follow_repo import FollowRepository


def get_profile(user_id: int, viewer_id: Optional[int] = None) -> Dict[str, Any]:
    with get_db() as conn:
        profile_repo = ProfileRepository(conn)
        profile = profile_repo.get_profile(user_id)
        if not profile:
            raise NotFoundError("User not found")

        # Check block
        if viewer_id and viewer_id != user_id:
            block_repo = BlockRepository(conn)
            if block_repo.is_blocked_either_direction(user_id, viewer_id):
                raise NotFoundError("User not found")

        # Stats
        stats = profile_repo.get_user_stats(user_id)
        profile.update(stats)

        # Follow counts
        follow_repo = FollowRepository(conn)
        profile["followers_count"] = follow_repo.get_followers_count(user_id)
        profile["following_count"] = follow_repo.get_following_count(user_id)

        # Viewer relationship
        profile["is_following"] = False
        profile["is_blocked"] = False
        if viewer_id and viewer_id != user_id:
            profile["is_following"] = follow_repo.is_following(viewer_id, user_id)
            block_repo = BlockRepository(conn)
            profile["is_blocked"] = block_repo.is_blocked(viewer_id, user_id)

        # Private profile: limited data for non-self viewers
        if (
            profile.get("profile_visibility") == "private"
            and viewer_id != user_id
        ):
            return {
                "id": profile["id"],
                "username": profile["username"],
                "display_name": profile.get("display_name"),
                "profile_image_url": profile.get("profile_image_url"),
                "avatar": profile.get("avatar"),
                "profile_visibility": "private",
                "is_following": profile["is_following"],
                "is_blocked": profile["is_blocked"],
            }

    return profile


def get_profile_by_username(
    username: str, viewer_id: Optional[int] = None
) -> Dict[str, Any]:
    with get_db() as conn:
        profile_repo = ProfileRepository(conn)
        profile = profile_repo.get_profile_by_username(username)
        if not profile:
            raise NotFoundError("User not found")
    return get_profile(profile["id"], viewer_id)


def update_profile(user_id: int, updates: Dict[str, Any]) -> Dict[str, Any]:
    display_name = updates.get("display_name")
    bio = updates.get("bio")
    profile_image_url = updates.get("profile_image_url")
    profile_visibility = updates.get("profile_visibility")

    if display_name is not None and len(display_name) > 50:
        raise ValidationError("Display name must be 50 characters or less")
    if bio is not None and len(bio) > 500:
        raise ValidationError("Bio must be 500 characters or less")
    if profile_visibility is not None and profile_visibility not in ("public", "private"):
        raise ValidationError("Profile visibility must be 'public' or 'private'")

    with get_db() as conn:
        profile_repo = ProfileRepository(conn)
        profile_repo.update_profile(
            user_id,
            display_name=display_name,
            bio=bio,
            profile_image_url=profile_image_url,
            profile_visibility=profile_visibility,
        )
    return get_profile(user_id, user_id)


def search_users(
    query: str, limit: int = 20, offset: int = 0
) -> Dict[str, Any]:
    with get_db() as conn:
        profile_repo = ProfileRepository(conn)
        users = profile_repo.search_users(query, limit, offset)
    return {"items": users}
