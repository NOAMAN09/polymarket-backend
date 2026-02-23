from typing import Any, Dict, List, Optional
from app.core.exceptions import NotFoundError
from app.database import get_db
from app.repositories.market_repo import MarketRepository
from app.services.dflow_client import dflow_client


def list_markets(
    page: int = 1,
    limit: int = 20,
    category: Optional[str] = None,
    search: Optional[str] = None,
) -> Dict[str, Any]:
    with get_db() as conn:
        repo = MarketRepository(conn)
        markets = repo.list_markets(page, limit, category, search)
        return {"items": markets, "page": page, "limit": limit}


def get_market(market_id: int) -> Dict[str, Any]:
    with get_db() as conn:
        repo = MarketRepository(conn)
        market = repo.find_by_id(market_id)
        if not market:
            raise NotFoundError("Market not found")
        return market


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
