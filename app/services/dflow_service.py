
import httpx
from typing import Optional, Dict, Any, List

from app.core.config import settings

class DFlowService:
    BASE_URL = "https://a.prediction-markets-api.dflow.net/api/v1"
    
    def __init__(self):
        headers = {"Accept": "application/json"}
        if settings.DFLOW_API_KEY:
            headers["x-api-key"] = settings.DFLOW_API_KEY
            
        self.client = httpx.AsyncClient(headers=headers, base_url=self.BASE_URL)

    async def get_markets(self, limit: int = 20, cursor: int = 0, status: str = "active") -> List[Dict[str, Any]]:
        """Fetch markets from DFlow Markets API."""
        # Endpoint: /markets
        try:
            params = {
                "limit": limit,
                "cursor": cursor,
                "status": status,
                "isInitialized": "true"
            }
            
            response = await self.client.get("/markets", params=params)
            if response.status_code == 200:
                data = response.json()
                # Return list directly or extract from wrapper
                # User snippet print(response.text) implies likely a list or wrapper.
                # Common pattern: {"markets": [...]} or just [...]. 
                # I'll return the whole JSON for inspection in the router loop first, 
                # or assume 'markets' key if typical. 
                # Let's return data first.
                return data
            return []
        except Exception as e:
            print(f"DFlow Sync Error: {e}")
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
