
import httpx
from typing import Optional, Dict, Any, List

from app.core.config import settings
from app.core.logging import logger

class DFlowService:
    BASE_URL = "https://a.prediction-markets-api.dflow.net/api/v1"

    def __init__(self):
        headers = {"Accept": "application/json"}
        if settings.DFLOW_API_KEY:
            headers["x-api-key"] = settings.DFLOW_API_KEY

        self.client = httpx.AsyncClient(headers=headers, base_url=self.BASE_URL)

    async def get_markets(self, limit: int = 20, cursor: int = 0, status: str = "active") -> List[Dict[str, Any]]:
        try:
            params = {
                "limit": limit,
                "cursor": cursor,
                "status": status,
                "isInitialized": "true"
            }
            response = await self.client.get("/markets", params=params)
            if response.status_code == 200:
                return response.json()
            return []
        except Exception as e:
            logger.error(f"DFlow Sync Error: {e}")
            return []

    async def get_market(self, market_id: str) -> Optional[Dict[str, Any]]:
        try:
            response = await self.client.get(f"/markets/{market_id}")
            if response.status_code == 200:
                return response.json()
            return None
        except Exception:
            return None

    async def close_client(self):
        await self.client.aclose()

dflow_service = DFlowService()
