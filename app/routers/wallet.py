
from fastapi import APIRouter, Depends, HTTPException
from app.database import get_db
from app.models.schemas import WalletBalance, Deposit, Withdrawal, Transaction, ResponseSuccess, ResponseError, User as UserSchema
from app.routers.auth import get_current_user
from app.services.privy_client import privy_client

router = APIRouter()

@router.get("/balance", response_model=ResponseSuccess)
def get_balance(current_user: UserSchema = Depends(get_current_user)):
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
def get_transactions(current_user: UserSchema = Depends(get_current_user)):
    with get_db() as conn:
        rows = conn.execute("SELECT id, type, amount, status, market_id, created_at FROM transactions WHERE user_id = ? ORDER BY created_at DESC", [current_user.id]).fetchall()
        
        columns = ['id', 'type', 'amount', 'status', 'market_id', 'created_at']
        txs = [dict(zip(columns, row)) for row in rows]
        return ResponseSuccess(data={"items": txs})

@router.post("/deposit", response_model=ResponseSuccess)
def deposit(deposit: Deposit, current_user: UserSchema = Depends(get_current_user)):
    with get_db() as conn:
        # Mock deposit
        conn.execute("UPDATE wallets SET total_balance = total_balance + ?, available_balance = available_balance + ? WHERE user_id = ?", 
                     [deposit.amount, deposit.amount, current_user.id])
        
        conn.execute("INSERT INTO transactions (user_id, type, amount, status) VALUES (?, 'DEPOSIT', ?, 'COMPLETED')",
                     [current_user.id, deposit.amount])
        
        return ResponseSuccess(data={"message": "Deposit successful", "amount": deposit.amount})

@router.post("/withdraw", response_model=ResponseSuccess)
def withdraw(withdrawal: Withdrawal, current_user: UserSchema = Depends(get_current_user)):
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
async def get_deposit_address(current_user: UserSchema = Depends(get_current_user)):
    # 1. Check local DB cache
    if current_user.wallet_address and current_user.wallet_address.startswith("0x"):
        return ResponseSuccess(data={"address": current_user.wallet_address})
    
    # 2. Fetch/Create from Privy
    try:
        # We use the user's internal ID or Privy DID as reference. 
        # But Privy 'create_wallet' creates a new wallet unrelated to a specific user unless linked.
        # However, the user asked for "standard privy server side wallets".
        # If we use Privy Embedded Wallets (delegated), we need the user's access token to interact? 
        # The user said "server side wallets" "backend get get a signer for the user funded server wallet".
        # This implies we (Backend) hold the key or control it.
        # Privy 'create_wallet' (POST /v1/wallets) creates a wallet owned by the App (Server).
        # We can assign this wallet to the user.
        
        wallet_data = await privy_client.create_wallet(chain_type="ethereum")
        address = wallet_data.get("address")
        wallet_id = wallet_data.get("id")
        
        # Save to DB
        with get_db() as conn:
            conn.execute("UPDATE users SET wallet_address = ? WHERE id = ?", [address, current_user.id])
            # We might want to store wallet_id too for signing later. 
            # For now, let's assume we store it in a new column or reuse a field if possible.
            # Schema has `wallet_address`. I should probably add `privy_wallet_id`.
            # For this MVP, I'll allow address return.
            # Ideally: ADD COLUMN privy_wallet_id to users.
            try:
                conn.execute("ALTER TABLE users ADD COLUMN privy_wallet_id VARCHAR")
            except:
                pass # Already exists or simplistic check
            
            conn.execute("UPDATE users SET privy_wallet_id = ? WHERE id = ?", [wallet_id, current_user.id])

        return ResponseSuccess(data={"address": address})
    except Exception as e:
        print(f"Error creating server wallet: {e}")
        return ResponseError(message="Could not generate deposit address")
