from typing import Any, Dict, List, Optional
from app.core.exceptions import NotFoundError
from app.database import get_db
from app.repositories.market_repo import MarketRepository
from app.repositories.activity_repo import ActivityRepository
from app.repositories.order_repo import OrderRepository
from app.services.dflow_client import dflow_client


def list_markets(
    page: int = 1,
    limit: int = 20,
    category: Optional[str] = None,
    search: Optional[str] = None,
    sort_by: Optional[str] = None,
) -> Dict[str, Any]:
    with get_db() as conn:
        repo = MarketRepository(conn)
        markets = repo.list_markets(page, limit, category, search, sort_by)
        total = repo.count_markets(category, search)
        has_more = (page * limit) < total
        return {
            "items": markets,
            "total": total,
            "page": page,
            "page_size": limit,
            "has_more": has_more,
        }


def get_market(market_id: int) -> Dict[str, Any]:
    with get_db() as conn:
        repo = MarketRepository(conn)
        market = repo.find_by_id(market_id)
        if not market:
            raise NotFoundError("Market not found")
        return market


def get_market_detail(market_id: int, user_id: Optional[int] = None) -> Dict[str, Any]:
    with get_db() as conn:
        market_repo = MarketRepository(conn)
        market = market_repo.find_by_id(market_id)
        if not market:
            raise NotFoundError("Market not found")

        activity_repo = ActivityRepository(conn)
        activities = activity_repo.get_market_activities(market_id)
        market["activity"] = activities

        if user_id:
            order_repo = OrderRepository(conn)
            position = order_repo.get_user_position_for_market(user_id, market_id)
            market["user_position"] = position
        else:
            market["user_position"] = None

        return market


def get_market_stats(market_id: int) -> Dict[str, Any]:
    with get_db() as conn:
        market_repo = MarketRepository(conn)
        market = market_repo.find_by_id(market_id)
        if not market:
            raise NotFoundError("Market not found")

        price_history = market_repo.get_price_history(market_id)

        # Compute volume_24h from orders in last 24h
        row = conn.execute(
            """SELECT COALESCE(SUM(amount), 0) FROM orders
               WHERE market_id = ? AND created_at >= CURRENT_TIMESTAMP - INTERVAL 1 DAY""",
            [market_id],
        ).fetchone()
        volume_24h = row[0] if row else 0

        return {
            "market_id": market_id,
            "volume_24h": volume_24h,
            "volume_total": market["volume"],
            "liquidity": market["liquidity"],
            "yes_price": market["yes_price"],
            "no_price": market["no_price"],
            "price_history": price_history,
        }


def get_trending(limit: int = 20) -> Dict[str, Any]:
    with get_db() as conn:
        repo = MarketRepository(conn)
        markets = repo.get_trending(limit)
        return {"items": markets}


def get_user_favorites(user_id: int) -> Dict[str, Any]:
    with get_db() as conn:
        repo = MarketRepository(conn)
        markets = repo.get_user_favorites(user_id)
        return {"items": markets}


def add_favorite(user_id: int, market_id: int) -> Dict[str, Any]:
    with get_db() as conn:
        repo = MarketRepository(conn)
        if not repo.find_by_id(market_id):
            raise NotFoundError("Market not found")
        added = repo.add_favorite(user_id, market_id)
        return {"favorited": added}


def remove_favorite(user_id: int, market_id: int) -> Dict[str, Any]:
    with get_db() as conn:
        repo = MarketRepository(conn)
        repo.remove_favorite(user_id, market_id)
        return {"message": "Favorite removed"}


def get_market_activity(market_id: int) -> Dict[str, Any]:
    with get_db() as conn:
        market_repo = MarketRepository(conn)
        if not market_repo.find_by_id(market_id):
            raise NotFoundError("Market not found")
        activity_repo = ActivityRepository(conn)
        activities = activity_repo.get_market_activities(market_id)
        return {"items": activities}


def create_market(
    title: str,
    description: Optional[str],
    category: str,
    start_date=None,
    end_date=None,
    creator_id: Optional[int] = None,
) -> Dict[str, Any]:
    with get_db() as conn:
        repo = MarketRepository(conn)
        market_id = repo.create(title, description, category, start_date, end_date, creator_id)

    if creator_id:
        from app.services import activity_service
        activity_service.log_activity(
            creator_id, "market_created", "market", market_id,
        )

    return {"id": market_id, "message": "Market created"}


async def sync_dflow() -> Dict[str, Any]:
    data = await dflow_client.get_markets()

    items: list = []
    if isinstance(data, list):
        items = data
    elif isinstance(data, dict) and "markets" in data:
        items = data["markets"]

    count = 0
    with get_db() as conn:
        repo = MarketRepository(conn)
        for m in items:
            title = m.get("title") or m.get("name", "Unknown Market")
            desc = m.get("description", "")
            if repo.upsert_from_dflow(title, desc):
                count += 1

    return {"synced": count, "message": f"Synced {count} markets from DFlow"}
