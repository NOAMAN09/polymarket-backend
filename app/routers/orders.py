
from fastapi import APIRouter, Depends, Query

from app.models.schemas import OrderCreate, OrderCashout, ResponseSuccess, User as UserSchema
from app.routers.auth import get_current_user
from app.services import order_service

router = APIRouter()


@router.post("/", response_model=ResponseSuccess)
async def place_order(order: OrderCreate, current_user: UserSchema = Depends(get_current_user)):
    data = await order_service.place_order(
        user_id=current_user.id,
        market_id=order.marketId,
        outcome=order.outcome,
        amount=order.amount,
        price=order.price,
    )
    return ResponseSuccess(data=data)


@router.get("/positions", response_model=ResponseSuccess)
def get_positions(current_user: UserSchema = Depends(get_current_user)):
    data = order_service.get_positions(current_user.id)
    return ResponseSuccess(data=data)


@router.post("/cashout", response_model=ResponseSuccess)
def cashout(body: OrderCashout, current_user: UserSchema = Depends(get_current_user)):
    data = order_service.cashout(current_user.id, body.positionId)
    return ResponseSuccess(data=data)


@router.get("/history", response_model=ResponseSuccess)
def get_order_history(
    page: int = 1,
    limit: int = 20,
    current_user: UserSchema = Depends(get_current_user),
):
    data = order_service.get_order_history(current_user.id, page, limit)
    return ResponseSuccess(data=data)


@router.get("/positions/{position_id}", response_model=ResponseSuccess)
def get_position(position_id: int, current_user: UserSchema = Depends(get_current_user)):
    data = order_service.get_position_by_id(position_id, current_user.id)
    return ResponseSuccess(data=data)


@router.delete("/{order_id}", response_model=ResponseSuccess)
def cancel_order(order_id: int, current_user: UserSchema = Depends(get_current_user)):
    data = order_service.cancel_order(order_id, current_user.id)
    return ResponseSuccess(data=data)
