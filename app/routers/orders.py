
from fastapi import APIRouter, Depends, HTTPException
from app.database import get_db
from app.models.schemas import OrderCreate, OrderCashout, ResponseSuccess, ResponseError, Position
from app.routers.auth import get_current_user, User
from app.services.math_utils import calculate_pnl, calculate_potential_payout

router = APIRouter()

@router.post("/", response_model=ResponseSuccess)
def place_order(order: OrderCreate, current_user: User = Depends(get_current_user)):
    with get_db() as conn:
        # 1. Check Balance
        wallet = conn.execute("SELECT available_balance FROM wallets WHERE user_id = ?", [current_user.id]).fetchone()
        if not wallet or wallet[0] < order.amount:
            raise HTTPException(status_code=400, detail="Insufficient funds")
        
        # 2. Get Market Price
        market = conn.execute("SELECT yes_price, no_price FROM markets WHERE id = ?", [order.marketId]).fetchone()
        if not market:
            raise HTTPException(status_code=404, detail="Market not found")
        yes_price, no_price = market
        
        price = yes_price if order.outcome.upper() == 'YES' else no_price
        shares = order.amount / price # Simple AMM/Book logic
        
        # 3. Lock Money
        conn.execute("UPDATE wallets SET available_balance = available_balance - ? WHERE user_id = ?", 
                     [order.amount, current_user.id])
        conn.execute("INSERT INTO transactions (user_id, type, amount, status, market_id) VALUES (?, 'BET', ?, 'COMPLETED', ?)",
                     [current_user.id, order.amount, order.marketId])
        
        # 4. Create Order & Position
        conn.execute(
            """INSERT INTO orders (user_id, market_id, outcome, amount, price, shares, status)
               VALUES (?, ?, ?, ?, ?, ?, 'FILLED')""",
            [current_user.id, order.marketId, order.outcome.upper(), order.amount, price, shares]
        )
        
        # Insert or Update Position (Simple Insert for history for now, usually would aggregate)
        conn.execute(
            """INSERT INTO positions (user_id, market_id, outcome, shares, avg_price, status)
               VALUES (?, ?, ?, ?, ?, 'OPEN')""",
            [current_user.id, order.marketId, order.outcome.upper(), shares, price]
        )

        return ResponseSuccess(data={"message": "Order placed", "shares": shares, "price": price})

@router.get("/positions", response_model=ResponseSuccess)
def get_positions(current_user: User = Depends(get_current_user)):
    with get_db() as conn:
        rows = conn.execute(
            """SELECT p.id, p.market_id, p.outcome, p.shares, p.avg_price, p.status, m.yes_price, m.no_price 
               FROM positions p
               JOIN markets m ON p.market_id = m.id
               WHERE p.user_id = ? AND p.status = 'OPEN'""", 
            [current_user.id]
        ).fetchall()
        
        res = []
        for r in rows:
            pid, mid, outcome, shares, avg_p, status, yp, np = r
            curr_p = yp if outcome == 'YES' else np
            
            # Use JIT math
            pnl = calculate_pnl(avg_p, curr_p, shares)
            curr_val = shares * curr_p
            
            res.append({
                "id": pid, "market_id": mid, "outcome": outcome, "shares": shares, 
                "avg_price": avg_p, "status": status, 
                "current_value": curr_val, "pnl": pnl
            })
            
        return ResponseSuccess(data={"items": res})
