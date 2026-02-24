import httpx
from typing import Dict, Any

from app.core.config import settings
from app.core.logging import logger

PRIVY_API_BASE = "https://auth.privy.io/api/v1"

class PrivyClient:
    def __init__(self):
        self.auth = (settings.PRIVY_APP_ID, settings.PRIVY_APP_SECRET)
        self.headers = {
            "privy-app-id": settings.PRIVY_APP_ID,
            "Content-Type": "application/json"
        }

    async def create_wallet(self, chain_type: str = "ethereum") -> Dict[str, Any]:
        url = f"{PRIVY_API_BASE}/wallets"
        payload = {"chain_type": chain_type}

        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=payload, auth=self.auth, headers=self.headers)
            if response.status_code not in (200, 201):
                logger.error(f"Privy Create Wallet Failed: {response.text}")
            response.raise_for_status()
            return response.json()

    async def get_wallet(self, wallet_id: str) -> Dict[str, Any]:
        url = f"{PRIVY_API_BASE}/wallets/{wallet_id}"
        async with httpx.AsyncClient() as client:
            response = await client.get(url, auth=self.auth, headers=self.headers)
            response.raise_for_status()
            return response.json()

    async def sign_and_execute(self, wallet_id: str, method: str, params: list) -> Dict[str, Any]:
        url = f"{PRIVY_API_BASE}/wallets/{wallet_id}/rpc"
        payload = {"method": method, "params": params}

        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=payload, auth=self.auth, headers=self.headers)
            response.raise_for_status()
            return response.json()

privy_client = PrivyClient()
