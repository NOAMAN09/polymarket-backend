
from fastapi import APIRouter, Depends, HTTPException, status, Header
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel
from typing import Optional, Annotated
import duckdb

from app.core.config import settings
from app.core import security
from app.database import get_db
from app.models.schemas import (
    UserCreate, UserLogin, Token, RefreshTokenReq, ResponseSuccess, ResponseError, 
    User as UserSchema, SignerCreate, SignupRequest, Signer
)

from app.core.privy_auth import verify_privy_token

# Removed incorrect privy package imports



router = APIRouter()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_STR}/auth/login")

async def get_current_user(
    authorization: Optional[str] = Header(None),
    # Fallback to oauth2_scheme if header not manually passed, for Swagger UI support implies Bearer
    token: str = Depends(oauth2_scheme) 
) -> UserSchema:
    # Prefer Authorization header if strictly passed, else token from OAuth2 scheme
    auth_token = authorization.replace("Bearer ", "") if authorization else token
    
    if not auth_token:
         raise HTTPException(status_code=401, detail="Missing authentication token")

    # 1. Try verifying as Privy Token
    privy_user_id = None
    try:
        # Verify with Privy using our custom module
        claims = verify_privy_token(auth_token)
        privy_user_id = claims.get("sub") 
    except HTTPException:
        # Re-raise if it's clearly a Privy token (optional, or just fall through to legacy)
        # For now, we swallow and try legacy if it fails, unless we want strict separation
        pass
    except Exception as e:
        pass
    
    user_id = None
    if privy_user_id:
        # User authenticated via Privy
        with get_db() as conn:
            user = conn.execute("SELECT id, email, username, password_hash, created_at, is_active, privy_did, wallet_address, avatar FROM users WHERE privy_did = ?", [privy_user_id]).fetchone()
            if not user:
                # User authenticated but not registered in our DB
                # You might return a special 'unregistered' status or just raise 401
                raise HTTPException(status_code=404, detail="User not registered. Call /auth/privy/register first.")
            
            # Map columns
            columns = ['id', 'email', 'username', 'password_hash', 'created_at', 'is_active', 'privy_did', 'wallet_address', 'avatar']
            return UserSchema(**dict(zip(columns, user)))

    # Fallback: Internal JWT
    try:
        payload = security.verify_token(auth_token)
        username: str = payload.get("sub")
        if username is None:
             raise HTTPException(status_code=401, detail="Invalid token")
        with get_db() as conn:
             user = conn.execute("SELECT id, email, username, password_hash, created_at, is_active, privy_did, wallet_address, avatar FROM users WHERE username = ?", [username]).fetchone()
             columns = ['id', 'email', 'username', 'password_hash', 'created_at', 'is_active', 'privy_did', 'wallet_address', 'avatar']
             return UserSchema(**dict(zip(columns, user)))
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )


class PrivyRegisterRequest(BaseModel):
    username: str
    email: Optional[str] = None

@router.post("/privy/register", response_model=ResponseSuccess)
async def register_privy_user(
    body: PrivyRegisterRequest,
    authorization: str = Header(...)
):
    """Register a user authenticated via Privy."""
    auth_token = authorization.replace("Bearer ", "")
    
    try:
        claims = verify_privy_token(auth_token)
        privy_did = claims["sub"]
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Invalid Privy Token: {str(e)}")

    with get_db() as conn:
        # Check if username taken
        existing = conn.execute("SELECT id FROM users WHERE username = ?", [body.username]).fetchone()
        if existing:
            raise HTTPException(status_code=400, detail="Username taken")
            
        # Check if already registered
        existing_did = conn.execute("SELECT id FROM users WHERE privy_did = ?", [privy_did]).fetchone()
        if existing_did:
             return ResponseSuccess(data={"message": "User already registered", "user_id": existing_did[0]})

        # Create
        # Password hash not needed for pure Privy users, but schema might require it. 
        # We'll set a placeholder or make it nullable. For now, random string.
        dummy_pw = security.get_password_hash(security.create_access_token({"sub": privy_did}))
        
        row = conn.execute(
            """INSERT INTO users (email, username, password_hash, privy_did) 
               VALUES (?, ?, ?, ?) RETURNING id""",
            [body.email, body.username, dummy_pw, privy_did]
        ).fetchone()
        user_id = row[0]
         
    return ResponseSuccess(data={"user_id": user_id, "username": body.username})

@router.post("/signup", response_model=ResponseSuccess)
def signup(request: SignupRequest):
    user_in = request.user
    signer = request.signer
    
    # Initialize Privy-related variables
    privy_did = f"did:privy:{user_in.username}" # Fallback/Default
    solana_address = None
    
    # Privy wallet creation is now handled via explicit service calls or lazily.
    # For signup, we just register the user.
    # The dedicated Server Wallet will be created/assigned when they access the trading features.


    with get_db() as conn:
        # Check existing
        existing = conn.execute("SELECT id FROM users WHERE email = ? OR username = ?", [user_in.email, user_in.username]).fetchone()
        if existing:
            raise HTTPException(status_code=400, detail="Email or Username already registered")
        
        # 2. Create User in DB
        hashed_pw = security.get_password_hash(user_in.password)
        conn.execute(
            """INSERT INTO users (email, username, password_hash, privy_did) 
               VALUES (?, ?, ?, ?)""",
            [user_in.email, user_in.username, hashed_pw, privy_did]
        )
        
        # Get ID
        user_id = conn.execute("SELECT id FROM users WHERE email = ?", [user_in.email]).fetchone()[0]
        
        # Add Signer if provided
        if signer:
            conn.execute(
                """INSERT INTO signers (user_id, public_key, type, permissions, status)
                   VALUES (?, ?, ?, ?, 'ACTIVE')""",
                [user_id, signer.public_key, signer.type, signer.permissions]
            )
            # Link main wallet address if empty
            conn.execute("UPDATE users SET wallet_address = ? WHERE id = ?", [signer.public_key, user_id])
        
        # Initialize Wallet balance (Internal Ledger)
        conn.execute("INSERT INTO wallets (user_id, total_balance, available_balance) VALUES (?, 1000, 1000)", [user_id]) 

        # Generate Tokens
        access_token = security.create_access_token(subject=user_id)
        refresh_token = security.create_refresh_token(subject=user_id)
        
        # Store refresh token
        conn.execute("INSERT INTO refresh_tokens (user_id, token_hash, expires_at) VALUES (?, ?, ?)", 
                     [user_id, refresh_token, "2099-01-01"]) # Simplified
        
        return ResponseSuccess(data={
            "user": {
                "id": user_id, 
                "email": user_in.email, 
                "username": user_in.username, 
                "wallet_address": signer.public_key if signer else None
            }, 
            "token": access_token, 
            "refreshToken": refresh_token
        })

@router.post("/signers", response_model=ResponseSuccess)
def add_signer(signer: SignerCreate, current_user: UserSchema = Depends(get_current_user)):
    """Add a delegated signer (maintained/permissioned by frontend)."""
    with get_db() as conn:
        # Check duplicate
        exists = conn.execute("SELECT id FROM signers WHERE public_key = ? AND user_id = ?", [signer.public_key, current_user.id]).fetchone()
        if exists:
            return ResponseSuccess(data={"message": "Signer already exists", "id": exists[0]})
            
        conn.execute(
            """INSERT INTO signers (user_id, public_key, type, permissions, status)
               VALUES (?, ?, ?, ?, 'ACTIVE')""",
            [current_user.id, signer.public_key, signer.type, signer.permissions]
        )
        return ResponseSuccess(data={"message": "Signer added"})

@router.get("/signers", response_model=ResponseSuccess)
def get_signers(current_user: UserSchema = Depends(get_current_user)):
    with get_db() as conn:
        rows = conn.execute("SELECT id, public_key, type, permissions, status, created_at FROM signers WHERE user_id = ?", [current_user.id]).fetchall()
        columns = ['id', 'public_key', 'type', 'permissions', 'status', 'created_at']
        items = [dict(zip(columns, row)) for row in rows]
        return ResponseSuccess(data={"items": items})

@router.post("/login", response_model=ResponseSuccess)
def login(user_in: UserLogin):
    with get_db() as conn:
        user = conn.execute("SELECT id, password_hash, email, username, wallet_address, privy_did FROM users WHERE email = ?", [user_in.email]).fetchone()
        if not user:
            raise HTTPException(status_code=400, detail="Incorrect email or password")
        
        user_id, pw_hash, email, username, wallet_addr, did = user
        
        if not security.verify_password(user_in.password, pw_hash):
             raise HTTPException(status_code=400, detail="Incorrect email or password")
             
        access_token = security.create_access_token(subject=user_id)
        refresh_token = security.create_refresh_token(subject=user_id)
        
        # Upsert refresh token
        conn.execute("INSERT INTO refresh_tokens (user_id, token_hash, expires_at) VALUES (?, ?, ?)", 
                     [user_id, refresh_token, "2099-01-01"])
        
        return ResponseSuccess(data={
            "user": {"id": user_id, "email": email, "username": username, "wallet_address": wallet_addr, "privy_did": did}, 
            "token": access_token, 
            "refreshToken": refresh_token
        })

@router.get("/me", response_model=ResponseSuccess)
def read_users_me(current_user: UserSchema = Depends(get_current_user)):
    return ResponseSuccess(data={"user": current_user})
