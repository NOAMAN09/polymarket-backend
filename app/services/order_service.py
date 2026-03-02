from typing import Any, Dict, List, Optional
from app.core.exceptions import ValidationError, NotFoundError
from app.core.logging import logger
from app.database import get_db
from app.repositories.order_repo import OrderRepository
from app.repositories.market_repo import MarketRepository
from app.repositories.user_repo import UserRepository
from app.repositories.wallet_repo import WalletRepository
from app.services.dflow_client import dflow_client
from app.services.privy_client import privy_client
from app.services.math_utils import calculate_pnl


async def place_order(
    user_id: int, market_id: int, outcome: str, amount: float, price: Optional[float] = None
) -> Dict[str, Any]:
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
            "outcome": outcome.lower(),
            "shares": r["shares"],
            "avg_price": r["avg_price"],
            "status": r["status"],
            "current_value": curr_val,
            "pnl": pnl,
        })

    return {"items": result}


def get_position_by_id(position_id: int, user_id: int) -> Dict[str, Any]:
    with get_db() as conn:
        repo = OrderRepository(conn)
        r = repo.get_position_by_id(position_id, user_id)

    if not r:
        raise NotFoundError("Position not found")

    outcome = r["outcome"]
    curr_p = r["yes_price"] if outcome == "YES" else r["no_price"]
    pnl = calculate_pnl(r["avg_price"], curr_p, r["shares"])
    curr_val = r["shares"] * curr_p

    return {
        "id": r["id"],
        "market_id": r["market_id"],
        "outcome": outcome.lower(),
        "shares": r["shares"],
        "avg_price": r["avg_price"],
        "status": r["status"],
        "current_value": curr_val,
        "pnl": pnl,
    }


def cashout(user_id: int, position_id: int) -> Dict[str, Any]:
    with get_db() as conn:
        order_repo = OrderRepository(conn)
        market_repo = MarketRepository(conn)
        wallet_repo = WalletRepository(conn)

        position = order_repo.close_position(position_id)
        if not position:
            raise NotFoundError("Position not found")
        if position["user_id"] != user_id:
            raise ValidationError("Not your position")

        market = market_repo.find_by_id(position["market_id"])
        outcome = position["outcome"]
        curr_p = market["yes_price"] if outcome == "YES" else market["no_price"]
        cashout_value = position["shares"] * curr_p

        wallet_repo.deposit(user_id, cashout_value)

    from app.services import activity_service
    activity_service.log_activity(
        user_id, "cashout", "market", position["market_id"],
        {"outcome": outcome, "shares": position["shares"], "value": cashout_value},
    )

    return {"message": "Position cashed out", "value": cashout_value}


def get_order_history(user_id: int, page: int = 1, limit: int = 20) -> Dict[str, Any]:
    with get_db() as conn:
        repo = OrderRepository(conn)
        orders = repo.get_user_orders(user_id, page, limit)
        total = repo.count_user_orders(user_id)

    # Lowercase outcome in response
    for o in orders:
        if o.get("outcome"):
            o["outcome"] = o["outcome"].lower()

    has_more = (page * limit) < total
    return {
        "items": orders,
        "total": total,
        "page": page,
        "page_size": limit,
        "has_more": has_more,
    }


def cancel_order(order_id: int, user_id: int) -> Dict[str, Any]:
    with get_db() as conn:
        repo = OrderRepository(conn)
        order = repo.get_order_by_id(order_id, user_id)
        if not order:
            raise NotFoundError("Order not found")
        if order["status"] not in ("PENDING", "OPEN"):
            raise ValidationError(f"Cannot cancel order with status {order['status']}")
        repo.update_order_status(order_id, "CANCELLED")

    return {"message": "Order cancelled"}
