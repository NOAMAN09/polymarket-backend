
import httpx
import time
import sys

BASE_URL = "http://localhost:8000/api"

def run_tests():
    print("Starting Verification Tests...")
    

    # 1. Signup
    print("\n[TEST] Auth Signup...")
    signup_payload = {
        "user": {
            "email": f"testuser_{int(time.time())}@example.com",
            "username": f"user_{int(time.time())}",
            "password": "password123"
        }
    }
    r = httpx.post(f"{BASE_URL}/auth/signup", json=signup_payload)
    if r.status_code != 200:
        print(f"FAILED: {r.text}")
        return
    
    data = r.json()['data']
    token = data['token']
    user_id = data['user']['id']
    print(f"SUCCESS: User created ID={user_id}, Token acquired.")
    
    headers = {"Authorization": f"Bearer {token}"}
    
    # 2. Get Me
    print("\n[TEST] Auth Me...")
    r = httpx.get(f"{BASE_URL}/auth/me", headers=headers)
    if r.status_code == 200:
        print(f"SUCCESS: {r.json()['data']['user']['email']}")
    else:
        print(f"FAILED: {r.text}")

    # 3. Create Market
    print("\n[TEST] Create Market...")
    market_data = {
        "title": "Will Bitcoin hit $100k by 2025?",
        "description": "BTC price prediction.",
        "category": "Crypto"
    }
    r = httpx.post(f"{BASE_URL}/markets/", json=market_data, headers=headers)
    if r.status_code == 200:
        market_id = r.json()['data']['id']
        print(f"SUCCESS: Market created ID={market_id}")
    else:
        print(f"FAILED: {r.text}")
        return

    # 4. Place Bet
    print("\n[TEST] Place Order...")
    order_data = {
        "marketId": market_id,
        "outcome": "YES",
        "amount": 50.0
    }
    r = httpx.post(f"{BASE_URL}/orders/", json=order_data, headers=headers)
    if r.status_code == 200:
        print(f"SUCCESS: Order placed. {r.json()['data']}")
    else:
        print(f"FAILED: {r.text}")

    # 5. Check Wallet
    print("\n[TEST] Check Wallet...")
    r = httpx.get(f"{BASE_URL}/wallet/balance", headers=headers)
    if r.status_code == 200:
        print(f"SUCCESS: {r.json()['data']}")
    else:
        print(f"FAILED: {r.text}")

    # 6. DFlow Sync (Mock/Integration)
    print("\n[TEST] DFlow Sync...")
    r = httpx.post(f"{BASE_URL}/markets/sync-dflow", params={"limit": 2}, headers=headers)
    if r.status_code == 200:
        print(f"SUCCESS: Synced. {r.json()['data']}")
    else:
        print(f"FAILED: {r.text}")

if __name__ == "__main__":
    # Wait for server to be up
    print("Waiting for server...")
    time.sleep(3) 
    try:
        run_tests()
    except Exception as e:
        print(f"ERROR: {e}")
