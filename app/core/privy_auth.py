import os
import jwt
from jwt.algorithms import get_default_algorithms
from fastapi import HTTPException, status, Request
import httpx
from typing import Optional, Dict, Any

# Environment variables should be loaded from .env
PRIVY_APP_ID = os.getenv("PRIVY_APP_ID")
PRIVY_VERIFICATION_KEY = os.getenv("PRIVY_VERIFICATION_KEY")
PRIVY_APP_SECRET = os.getenv("PRIVY_APP_SECRET")

async def get_privy_verification_key() -> str:
    """
    Fetches the Privy verification key.
    Ideally, this refers to PRIVY_VERIFICATION_KEY environment variable.
    If not set, it could fetch from JWKS (less common for Privy server-side verification but possible).
    """
    if PRIVY_VERIFICATION_KEY:
        return PRIVY_VERIFICATION_KEY.replace("\\n", "\n")
    
    # Fallback to fetching if we implemented JWKS fetching, but for now specific key is safer
    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="Privy Verification Key not configured"
    )

def verify_privy_token(token: str) -> Dict[str, Any]:
    """
    Verifies a Privy Access Token.
    """
    if not PRIVY_APP_ID:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Privy App ID not configured"
        )
        
    verification_key = os.getenv("PRIVY_VERIFICATION_KEY")
    if not verification_key:
         raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Privy Verification Key not configured"
        )
    
    # Format key correctly if it's a single line string in env
    formatted_key = verification_key.replace("\\n", "\n")
    if "-----BEGIN PUBLIC KEY-----" not in formatted_key:
        formatted_key = f"-----BEGIN PUBLIC KEY-----\n{formatted_key}\n-----END PUBLIC KEY-----"

    try:
        # Decode and verify the token
        # Privy tokens use ES256
        payload = jwt.decode(
            token,
            formatted_key,
            algorithms=["ES256"],
            audience=PRIVY_APP_ID,
            issuer="privy.io"
        )
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired"
        )
    except jwt.InvalidTokenError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid token: {str(e)}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Authentication failed: {str(e)}"
        )
