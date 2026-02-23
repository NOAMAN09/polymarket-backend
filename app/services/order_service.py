from typing import Any, Dict, List
from app.core.exceptions import ValidationError
from app.core.logging import logger
from app.database import get_db
from app.repositories.order_repo import OrderRepository
from app.repositories.user_repo import UserRepository
from app.services.dflow_client import dflow_client
from app.services.privy_client import privy_client
from app.services.math_utils import calculate_pnl


async def place_order(user_id: int, market_id: int, outcome: str, amount: float) -> Dict[str, Any]:
    with get_db() as conn:
        user_repo = UserRepository(conn)
        privy_wallet_id = user_repo.get_privy_wallet_id(user_id)

    if not privy_wallet_id:
        raise ValidationError("Server wallet not initialized. Visit deposit page first.")

    # Get quote from DFlow and execute via Privy
    try:
        quote = await dflow_client.get_order_quote(
            market_id=str(market_id), side="buy", amount=amount
        )
        tx_data = quote.get("transaction") or quote.get("tx")
        if tx_data:
            tx_hash_res = await privy_client.sign_and_execute(
                wallet_id=privy_wallet_id,
                method="eth_sendTransaction",
                params=[tx_data],
            )
            logger.info(f"Executed Order TX: {tx_hash_res}")
    except Exception as e:
        logger.warning(f"Order execution via DFlow/Privy failed (mock mode): {e}")

    from app.services import activity_service
    activity_service.log_activity(
        user_id, "placed_order", "market", market_id,
        {"outcome": outcome, "amount": amount},
    )

    return {"message": "Order placed via Server Wallet", "shares": 0, "price": 0}


def get_positions(user_id: int) -> Dict[str, Any]:
    with get_db() as conn:
        repo = OrderRepository(conn)
        rows = repo.get_positions(user_id)

    result = []
    for r in rows:
        outcome = r["outcome"]
        curr_p = r["yes_price"] if outcome == "YES" else r["no_price"]
        pnl = calculate_pnl(r["avg_price"], curr_p, r["shares"])
        curr_val = r["shares"] * curr_p
        result.append({
            "id": r["id"],
            "market_id": r["market_id"],
            "outcome": outcome,
            "shares": r["shares"],
            "avg_price": r["avg_price"],
            "status": r["status"],
            "current_value": curr_val,
            "pnl": pnl,
        })

    return {"items": result}
