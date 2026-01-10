
import httpx
import time
import sys

BASE_URL = "http://localhost:8000/api"

def run_tests():
    print("Starting Verification Tests (Signers Flow)...")
    
    # 1. Signup with Signer
    print("\n[TEST] Auth Signup with Signer...")
    ts = int(time.time())
    signup_data = {
        "email": f"testuser_{ts}@example.com",
        "username": f"user_{ts}",
        "password": "password123"
    }
    signer_data = {
        "public_key": f"SolanaWalletAddress_{ts}",
        "type": "SOLANA",
        "permissions": "full"
    }
    

    # Update to match SignupRequest schema
    payload = {
        "user": signup_data,
        "signer": signer_data
    }
    
    r = httpx.post(f"{BASE_URL}/auth/signup", json=payload)
    if r.status_code != 200:
        print(f"FAILED Signup: {r.text}")
        return
    
    data = r.json()['data']
    token = data['token']
    user_id = data['user']['id']
    print(f"SUCCESS: User created ID={user_id}")
    
    headers = {"Authorization": f"Bearer {token}"}
    
    # 2. Add Signer
    print("\n[TEST] Add Signer...")
    r = httpx.post(f"{BASE_URL}/auth/signers", json=signer_data, headers=headers)
    if r.status_code == 200:
        print(f"SUCCESS: Signer Added. {r.json()['data']}")
    else:
        print(f"FAILED: {r.text}")

    # 3. List Signers
    print("\n[TEST] List Signers...")
    r = httpx.get(f"{BASE_URL}/auth/signers", headers=headers)
    if r.status_code == 200:
        items = r.json()['data']['items']
        print(f"SUCCESS: Found {len(items)} signers.")
    else:
        print(f"FAILED: {r.text}")

if __name__ == "__main__":
    print("Waiting for server...")
    time.sleep(3) 
    try:
        run_tests()
    except Exception as e:
        print(f"ERROR: {e}")
