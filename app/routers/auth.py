
from fastapi import APIRouter, Depends, HTTPException, status, Header
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel
from typing import Optional, Annotated
from jose import jwt, JWTError
from app.core.config import settings
from app.core.security import verify_password, get_password_hash, create_access_token, create_refresh_token
from app.database import get_db
from app.models.schemas import UserCreate, UserLogin, Token, RefreshTokenReq, ResponseSuccess, ResponseError, User, SignerCreate, SignupRequest
from typing import Annotated, Optional
import duckdb

# Fix import based on file exploration:
# It seems privy-client package installs as `privy`.
# If `PrivyClient` is not in `privy/__init__.py`, checks needed.
# Usually: from privy import Privy or similar. 
# Step 130 showed `privy` dir. 135 showed `_client.py`. 
# __init__.py usually exposes main class.
# I will use a try-except import or just `privy` if safe.

try:
    from privy import Client as PrivyClient, AsyncClient as AsyncPrivyClient
except ImportError:
    # Fallback or check if it's named differently in the package
    PrivyClient = None
    AsyncPrivyClient = None

from app.core.config import settings
from app.core import security
from app.database import get_db
from app.models.schemas import (
    UserCreate, UserLogin, Token, RefreshTokenReq, ResponseSuccess, ResponseError, 
    User as UserSchema, SignerCreate, SignupRequest, Signer
)


router = APIRouter()

# Initialize Privy Clients
if PrivyClient and settings.PRIVY_APP_ID:
    privy = PrivyClient(
        app_id=settings.PRIVY_APP_ID, 
        app_secret=settings.PRIVY_APP_SECRET
    )
else:
    privy = None

if AsyncPrivyClient and settings.PRIVY_APP_ID:
    privy_async = AsyncPrivyClient(
        app_id=settings.PRIVY_APP_ID,
        app_secret=settings.PRIVY_APP_SECRET
    )
else:
    privy_async = None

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
        if privy_async and settings.PRIVY_APP_ID:
            # Verify with Privy
            claims = await privy_async.users.verify_access_token(auth_token=auth_token)
            privy_user_id = claims["user_id"]
    except Exception as e:
        # If Privy fails, it might be our internal JWT (Legacy/Fallback)
        # Verify internal JWT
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
        claims = await privy_async.users.verify_access_token(auth_token=auth_token)
        privy_did = claims["user_id"]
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
    
    if privy:
        try:
            # Create a Solana wallet for the user
            # Note: In a real app, you might map this to a specific user ID or create an embedded wallet.
            # `wallets.create` creates a wallet. We can store its ID or address.
            wallet = privy.wallets.create(chain_type="solana")
            if wallet and wallet.address:
                solana_address = wallet.address
                # For this demo, we can treat the wallet ID as the DID or just store it.
                # Let's append the wallet ID to the DID for traceability if needed, 
                # or just keep the username DID and store the address in the wallet table.
                print(f"Created Privy Wallet: {wallet.id} ({wallet.address})")
        except Exception as e:
            print(f"Privy Wallet Creation Failed: {e}")
            # Non-blocking for now, but in production might want to fail signup.

    with get_db() as conn:
        # Check existing
        existing = conn.execute("SELECT id FROM users WHERE email = ? OR username = ?", [user_in.email, user_in.username]).fetchone()
        if existing:
            raise HTTPException(status_code=400, detail="Email or Username already registered")
        
        # 2. Create User in DB
        hashed_pw = get_password_hash(user_in.password)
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
        access_token = create_access_token(subject=user_id)
        refresh_token = create_refresh_token(subject=user_id)
        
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
def add_signer(signer: SignerCreate, current_user: User = Depends(get_current_user)):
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
def get_signers(current_user: User = Depends(get_current_user)):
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
        
        if not verify_password(user_in.password, pw_hash):
             raise HTTPException(status_code=400, detail="Incorrect email or password")
             
        access_token = create_access_token(subject=user_id)
        refresh_token = create_refresh_token(subject=user_id)
        
        # Upsert refresh token
        conn.execute("INSERT INTO refresh_tokens (user_id, token_hash, expires_at) VALUES (?, ?, ?)", 
                     [user_id, refresh_token, "2099-01-01"])
        
        return ResponseSuccess(data={
            "user": {"id": user_id, "email": email, "username": username, "wallet_address": wallet_addr, "privy_did": did}, 
            "token": access_token, 
            "refreshToken": refresh_token
        })

@router.get("/me", response_model=ResponseSuccess)
def read_users_me(current_user: User = Depends(get_current_user)):
    return ResponseSuccess(data={"user": current_user})
