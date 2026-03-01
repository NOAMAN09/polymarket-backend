
from fastapi import APIRouter, Depends, Query
from typing import Optional

from app.models.schemas import MarketCreate, ResponseSuccess, User as UserSchema
from app.routers.auth import get_current_user, optional_current_user
from app.services import market_service

router = APIRouter()


@router.get("/", response_model=ResponseSuccess)
def list_markets(
    page: int = 1,
    limit: int = 20,
    category: Optional[str] = None,
    search: Optional[str] = None,
    sort_by: Optional[str] = Query(None, alias="sortBy"),
):
    data = market_service.list_markets(page, limit, category, search, sort_by)
    return ResponseSuccess(data=data)


@router.post("/", response_model=ResponseSuccess)
def create_market(market: MarketCreate, current_user: UserSchema = Depends(get_current_user)):
    data = market_service.create_market(
        title=market.title,
        description=market.description,
        category=market.category,
        start_date=market.start_date,
        end_date=market.end_date,
        creator_id=current_user.id,
    )
    return ResponseSuccess(data=data)


@router.get("/trending", response_model=ResponseSuccess)
def get_trending(limit: int = 20):
    data = market_service.get_trending(limit)
    return ResponseSuccess(data=data)


@router.get("/favorites", response_model=ResponseSuccess)
def get_favorites(current_user: UserSchema = Depends(get_current_user)):
    data = market_service.get_user_favorites(current_user.id)
    return ResponseSuccess(data=data)


@router.post("/sync-dflow", response_model=ResponseSuccess)
async def sync_from_dflow():
    data = await market_service.sync_dflow()
    return ResponseSuccess(data=data)


@router.get("/{id}", response_model=ResponseSuccess)
def get_market(id: int, current_user: Optional[UserSchema] = Depends(optional_current_user)):
    user_id = current_user.id if current_user else None
    data = market_service.get_market_detail(id, user_id)
    return ResponseSuccess(data=data)


@router.get("/{id}/stats", response_model=ResponseSuccess)
def get_market_stats(id: int):
    data = market_service.get_market_stats(id)
    return ResponseSuccess(data=data)


@router.get("/{id}/activity", response_model=ResponseSuccess)
def get_market_activity(id: int):
    data = market_service.get_market_activity(id)
    return ResponseSuccess(data=data)


@router.post("/{id}/favorite", response_model=ResponseSuccess)
def add_favorite(id: int, current_user: UserSchema = Depends(get_current_user)):
    data = market_service.add_favorite(current_user.id, id)
    return ResponseSuccess(data=data)


@router.delete("/{id}/favorite", response_model=ResponseSuccess)
def remove_favorite(id: int, current_user: UserSchema = Depends(get_current_user)):
    data = market_service.remove_favorite(current_user.id, id)
    return ResponseSuccess(data=data)
