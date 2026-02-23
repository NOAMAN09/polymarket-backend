from fastapi import APIRouter, Depends, Query

from app.models.schemas import BlockRequest, ReportCreate, ResponseSuccess, User as UserSchema
from app.routers.auth import get_current_user
from app.services import moderation_service

router = APIRouter()


@router.post("/block", response_model=ResponseSuccess)
def block_user(
    body: BlockRequest,
    current_user: UserSchema = Depends(get_current_user),
):
    data = moderation_service.block_user(current_user.id, body.userId)
    return ResponseSuccess(data=data)


@router.delete("/block/{user_id}", response_model=ResponseSuccess)
def unblock_user(
    user_id: int,
    current_user: UserSchema = Depends(get_current_user),
):
    data = moderation_service.unblock_user(current_user.id, user_id)
    return ResponseSuccess(data=data)


@router.get("/blocked", response_model=ResponseSuccess)
def get_blocked_users(current_user: UserSchema = Depends(get_current_user)):
    data = moderation_service.get_blocked_users(current_user.id)
    return ResponseSuccess(data=data)


@router.post("/report", response_model=ResponseSuccess)
def report_content(
    body: ReportCreate,
    current_user: UserSchema = Depends(get_current_user),
):
    data = moderation_service.report_content(
        reporter_id=current_user.id,
        content_type=body.contentType,
        content_id=body.contentId,
        reason=body.reason,
        description=body.description,
    )
    return ResponseSuccess(data=data)


@router.get("/reports", response_model=ResponseSuccess)
def list_reports(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: UserSchema = Depends(get_current_user),
):
    data = moderation_service.list_reports(limit, offset)
    return ResponseSuccess(data=data)


@router.patch("/reports/{report_id}", response_model=ResponseSuccess)
def resolve_report(
    report_id: int,
    action: str = Query(...),
    current_user: UserSchema = Depends(get_current_user),
):
    data = moderation_service.resolve_report(report_id, current_user.id, action)
    return ResponseSuccess(data=data)
