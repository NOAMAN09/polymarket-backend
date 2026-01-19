import asyncio
import httpx
import json
import os
from app.services.dflow_client import dflow_client

# Set env for testing if needed, though dflow_client reads from env at init.
# os.environ["DFLOW_API_KEY"] = "YOUR_API_KEY_HERE" 

async def test_markets():
    print("Testing Markets API...")
    try:
        # Try fetching with explicit params
        markets = await dflow_client.get_markets(params={"limit": 100})
        print(f"Markets Response Code: OK")
        print("Raw Response Keys:", list(markets.keys()) if isinstance(markets, dict) else "Not a dict")
        print("Raw Response Sample:", json.dumps(markets, indent=2)[:500]) # First 500 chars

        print(f"Markets Count: {len(markets.get('markets', []))}")
        if markets.get('markets'):
            print("Sample Market:", json.dumps(markets['markets'][0], indent=2))
        else:
            print("No markets found or empty response.")
    except Exception as e:
        print(f"Markets API Failed: {e}")

async def test_quote():
    print("\nTesting Quote API (Mock parameters)...")
    try:
        # Assuming a dummy market ID and side for checking connectivity/auth
        # This will likely fail with "Invalid Market" but confirm connectivity.
        quote = await dflow_client.get_order_quote("test-market", "buy", 10.0)
        print("Quote Response:", json.dumps(quote, indent=2))
    except httpx.HTTPStatusError as e:
        print(f"Quote API Error: {e.response.status_code} - {e.response.text}")
    except Exception as e:
        print(f"Quote API Failed: {e}")

async def main():
    await test_markets()
    await test_quote()

if __name__ == "__main__":
    asyncio.run(main())
