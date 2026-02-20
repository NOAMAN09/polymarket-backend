
from fastapi import APIRouter, Depends

from app.models.schemas import Deposit, Withdrawal, ResponseSuccess, User as UserSchema
from app.routers.auth import get_current_user
from app.services import wallet_service

router = APIRouter()

@router.get("/balance", response_model=ResponseSuccess)
def get_balance(current_user: UserSchema = Depends(get_current_user)):
    data = wallet_service.get_balance(current_user.id)
    return ResponseSuccess(data=data)

@router.get("/transactions", response_model=ResponseSuccess)
def get_transactions(current_user: UserSchema = Depends(get_current_user)):
    data = wallet_service.get_transactions(current_user.id)
    return ResponseSuccess(data=data)

@router.post("/deposit", response_model=ResponseSuccess)
def deposit(deposit: Deposit, current_user: UserSchema = Depends(get_current_user)):
    data = wallet_service.deposit(current_user.id, deposit.amount)
    return ResponseSuccess(data=data)

@router.post("/withdraw", response_model=ResponseSuccess)
def withdraw(withdrawal: Withdrawal, current_user: UserSchema = Depends(get_current_user)):
    data = wallet_service.withdraw(current_user.id, withdrawal.amount)
    return ResponseSuccess(data=data)

@router.get("/deposit-address", response_model=ResponseSuccess)
async def get_deposit_address(current_user: UserSchema = Depends(get_current_user)):
    data = await wallet_service.get_deposit_address(current_user.id, current_user.wallet_address)
    return ResponseSuccess(data=data)
