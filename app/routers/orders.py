
from fastapi import APIRouter, Depends

from app.models.schemas import OrderCreate, ResponseSuccess, User as UserSchema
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
    )
    return ResponseSuccess(data=data)

@router.get("/positions", response_model=ResponseSuccess)
def get_positions(current_user: UserSchema = Depends(get_current_user)):
    data = order_service.get_positions(current_user.id)
    return ResponseSuccess(data=data)
