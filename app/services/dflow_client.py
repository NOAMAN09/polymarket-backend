import httpx
import os
from typing import Optional, Dict, Any, List

# DFlow Endpoints
# User feedback: Markets are on a different URL than Quotes
MARKETS_BASE_URL = "https://prediction-markets-api.dflow.net"
QUOTE_BASE_URL = "https://b.quote-api.dflow.net"

# If auth is needed via header
DFLOW_API_KEY = os.getenv("DFLOW_API_KEY") 

class DflowClient:
    def __init__(self):
        self.markets_url = MARKETS_BASE_URL
        self.quote_url = QUOTE_BASE_URL
        self.headers = {
             "Content-Type": "application/json"
        }
        if DFLOW_API_KEY:
             self.headers["x-api-key"] = DFLOW_API_KEY

    async def get_markets(self, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Proxies DFlow Markets API
        """
        # Endpoint: /api/v1/markets
        url = f"{self.markets_url}/api/v1/markets" 
        
        async with httpx.AsyncClient() as client:
            response = await client.get(url, params=params, headers=self.headers)
            if response.status_code == 200:
                return response.json()
            return {"markets": []}

    async def get_order_quote(self, market_id: str, side: str, amount: float) -> Dict[str, Any]:
        """
        Get a quote/transaction payload for an order.
        """
        url = f"{self.quote_url}/quote" 
        
        params = {
            "marketId": market_id,
            "side": side,
            "amount": str(amount)
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.get(url, params=params, headers=self.headers)
            response.raise_for_status()
            return response.json()

dflow_client = DflowClient()
