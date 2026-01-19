import os
import httpx
from fastapi import HTTPException
from typing import Optional, Dict, Any

from app.core.config import settings

# Base URL for Privy API
PRIVY_API_BASE = "https://auth.privy.io/api/v1"

class PrivyClient:
    def __init__(self):
        if not settings.PRIVY_APP_ID or not settings.PRIVY_APP_SECRET:
            # Warnings or skips for dev if needed, but for now raise or log
            pass
        
        self.auth = (settings.PRIVY_APP_ID, settings.PRIVY_APP_SECRET)
        self.headers = {
            "privy-app-id": settings.PRIVY_APP_ID,
            "Content-Type": "application/json"
        }

    async def create_wallet(self, chain_type: str = "ethereum") -> Dict[str, Any]:
        """
        Creates a new server-side wallet.
        """
        url = f"{PRIVY_API_BASE}/wallets"
        payload = {
            "chain_type": chain_type
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=payload, auth=self.auth, headers=self.headers)
            
            if response.status_code != 200 and response.status_code != 201:
                # Handle error
                print(f"Privy Create Wallet Failed: {response.text}")
                # Fallback or raise
                # If 403/401 check credentials
                # For now raise
                pass
            
            response.raise_for_status()
            return response.json()

    async def get_wallet(self, wallet_id: str) -> Dict[str, Any]:
        url = f"{PRIVY_API_BASE}/wallets/{wallet_id}"
        async with httpx.AsyncClient() as client:
            response = await client.get(url, auth=self.auth, headers=self.headers)
            response.raise_for_status()
            return response.json()
            
    async def sign_and_execute(self, wallet_id: str, method: str, params: list) -> Dict[str, Any]:
        """
        Executes a JSON-RPC method on the wallet (e.g., eth_sendTransaction).
        """
        url = f"{PRIVY_API_BASE}/wallets/{wallet_id}/rpc"
        payload = {
            "method": method,
            "params": params
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=payload, auth=self.auth, headers=self.headers)
            response.raise_for_status()
            return response.json()

privy_client = PrivyClient()
