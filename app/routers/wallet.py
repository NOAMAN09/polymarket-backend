
from fastapi import APIRouter, Depends, HTTPException
from app.database import get_db
from app.models.schemas import WalletBalance, Deposit, Withdrawal, Transaction, ResponseSuccess, ResponseError
from app.routers.auth import get_current_user, User

router = APIRouter()

@router.get("/balance", response_model=ResponseSuccess)
def get_balance(current_user: User = Depends(get_current_user)):
    with get_db() as conn:
        row = conn.execute("SELECT total_balance, available_balance, locked_balance FROM wallets WHERE user_id = ?", [current_user.id]).fetchone()
        if not row:
            # Should exist from signup, but safe check
            return ResponseSuccess(data={"total": 0, "available": 0, "locked": 0})
        
        return ResponseSuccess(data={
            "total": row[0],
            "available": row[1],
            "locked": row[2]
        })

@router.get("/transactions", response_model=ResponseSuccess)
def get_transactions(current_user: User = Depends(get_current_user)):
    with get_db() as conn:
        rows = conn.execute("SELECT id, type, amount, status, market_id, created_at FROM transactions WHERE user_id = ? ORDER BY created_at DESC", [current_user.id]).fetchall()
        
        columns = ['id', 'type', 'amount', 'status', 'market_id', 'created_at']
        txs = [dict(zip(columns, row)) for row in rows]
        return ResponseSuccess(data={"items": txs})

@router.post("/deposit", response_model=ResponseSuccess)
def deposit(deposit: Deposit, current_user: User = Depends(get_current_user)):
    with get_db() as conn:
        # Mock deposit
        conn.execute("UPDATE wallets SET total_balance = total_balance + ?, available_balance = available_balance + ? WHERE user_id = ?", 
                     [deposit.amount, deposit.amount, current_user.id])
        
        conn.execute("INSERT INTO transactions (user_id, type, amount, status) VALUES (?, 'DEPOSIT', ?, 'COMPLETED')",
                     [current_user.id, deposit.amount])
        
        return ResponseSuccess(data={"message": "Deposit successful", "amount": deposit.amount})

@router.post("/withdraw", response_model=ResponseSuccess)
def withdraw(withdrawal: Withdrawal, current_user: User = Depends(get_current_user)):
    with get_db() as conn:
        wallet = conn.execute("SELECT available_balance FROM wallets WHERE user_id = ?", [current_user.id]).fetchone()
        if not wallet or wallet[0] < withdrawal.amount:
            raise HTTPException(status_code=400, detail="Insufficient funds")
            
        conn.execute("UPDATE wallets SET total_balance = total_balance - ?, available_balance = available_balance - ? WHERE user_id = ?", 
                     [withdrawal.amount, withdrawal.amount, current_user.id])
                     
        conn.execute("INSERT INTO transactions (user_id, type, amount, status) VALUES (?, 'WITHDRAWAL', ?, 'COMPLETED')",
                     [current_user.id, withdrawal.amount])
        
        return ResponseSuccess(data={"message": "Withdrawal successful"})

@router.get("/deposit-address", response_model=ResponseSuccess)
def get_deposit_address(current_user: User = Depends(get_current_user)):
    # In a real crypto app, this would be their deposit address on chain.
    # We'll return the wallet address or a placeholder.
    if current_user.wallet_address:
         return ResponseSuccess(data={"address": current_user.wallet_address})
    return ResponseSuccess(data={"address": "fake-deposit-address-update-with-privy"})
