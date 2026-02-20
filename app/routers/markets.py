
from fastapi import APIRouter, Depends, Query
from typing import Optional

from app.models.schemas import MarketCreate, ResponseSuccess, User as UserSchema
from app.routers.auth import get_current_user
from app.services import market_service

router = APIRouter()

@router.get("/", response_model=ResponseSuccess)
def list_markets(
    page: int = 1,
    limit: int = 20,
    category: Optional[str] = None,
    search: Optional[str] = None,
):
    data = market_service.list_markets(page, limit, category, search)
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

@router.get("/{id}", response_model=ResponseSuccess)
def get_market(id: int):
    data = market_service.get_market(id)
    return ResponseSuccess(data=data)

@router.post("/sync-dflow", response_model=ResponseSuccess)
async def sync_from_dflow():
    data = await market_service.sync_dflow()
    return ResponseSuccess(data=data)
