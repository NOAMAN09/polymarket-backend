from typing import Any, Dict, List, Optional
from app.core.exceptions import NotFoundError, ValidationError, DuplicateError
from app.database import get_db
from app.repositories.block_repo import BlockRepository
from app.repositories.report_repo import ReportRepository
from app.repositories.user_repo import UserRepository
from app.repositories.follow_repo import FollowRepository


def block_user(blocker_id: int, blocked_id: int) -> Dict[str, Any]:
    if blocker_id == blocked_id:
        raise ValidationError("Cannot block yourself")
    with get_db() as conn:
        user_repo = UserRepository(conn)
        if not user_repo.find_by_id(blocked_id):
            raise NotFoundError("User not found")
        block_repo = BlockRepository(conn)
        if block_repo.is_blocked(blocker_id, blocked_id):
            raise DuplicateError("User already blocked")
        block_repo.block(blocker_id, blocked_id)
        # Auto-unfollow both directions
        follow_repo = FollowRepository(conn)
        follow_repo.unfollow(blocker_id, blocked_id)
        follow_repo.unfollow(blocked_id, blocker_id)
    return {"message": "User blocked"}


def unblock_user(blocker_id: int, blocked_id: int) -> Dict[str, Any]:
    with get_db() as conn:
        block_repo = BlockRepository(conn)
        if not block_repo.is_blocked(blocker_id, blocked_id):
            raise NotFoundError("Block not found")
        block_repo.unblock(blocker_id, blocked_id)
    return {"message": "User unblocked"}


def get_blocked_users(user_id: int) -> Dict[str, Any]:
    with get_db() as conn:
        block_repo = BlockRepository(conn)
        users = block_repo.get_blocked_users(user_id)
    return {"items": users}


def report_content(
    reporter_id: int,
    content_type: str,
    content_id: int,
    reason: str,
    description: Optional[str] = None,
) -> Dict[str, Any]:
    reported_user_id = None
    with get_db() as conn:
        # Auto-resolve reported_user_id from content
        if content_type == "user":
            reported_user_id = content_id
        elif content_type == "comment":
            row = conn.execute(
                "SELECT user_id FROM comments WHERE id = ?", [content_id]
            ).fetchone()
            if row:
                reported_user_id = row[0]
        elif content_type == "market":
            row = conn.execute(
                "SELECT creator_id FROM markets WHERE id = ?", [content_id]
            ).fetchone()
            if row:
                reported_user_id = row[0]

        report_repo = ReportRepository(conn)
        report_id = report_repo.create(
            reporter_id=reporter_id,
            content_type=content_type,
            content_id=content_id,
            reason=reason,
            description=description,
            reported_user_id=reported_user_id,
        )
    return {"id": report_id, "message": "Report submitted"}


def list_reports(limit: int = 20, offset: int = 0) -> Dict[str, Any]:
    with get_db() as conn:
        report_repo = ReportRepository(conn)
        reports = report_repo.list_pending(limit, offset)
    return {"items": reports}


def resolve_report(report_id: int, admin_id: int, action: str) -> Dict[str, Any]:
    with get_db() as conn:
        report_repo = ReportRepository(conn)
        report = report_repo.find_by_id(report_id)
        if not report:
            raise NotFoundError("Report not found")
        if report["status"] != "pending":
            raise ValidationError("Report already resolved")
        if action == "resolve":
            report_repo.resolve(report_id, admin_id)
        elif action == "dismiss":
            report_repo.dismiss(report_id, admin_id)
        else:
            raise ValidationError("Action must be 'resolve' or 'dismiss'")
    return {"message": f"Report {action}d"}
