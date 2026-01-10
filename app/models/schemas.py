
from pydantic import BaseModel, EmailStr
from typing import Optional, List, Any, Dict
from datetime import datetime

# Auth
class UserBase(BaseModel):
    email: EmailStr
    username: str

class UserCreate(UserBase):
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class SignupRequest(BaseModel):
    user: UserCreate
    signer: Optional['SignerCreate'] = None

class User(UserBase):
    id: int
    wallet_address: Optional[str] = None
    avatar: Optional[str] = None
    privy_did: Optional[str] = None
    created_at: datetime
    
    class Config:
        from_attributes = True

class SignerCreate(BaseModel):
    public_key: str
    type: str = "SOLANA" # SOLANA, ETHEREUM
    permissions: Optional[str] = None

class Signer(BaseModel):
    id: int
    user_id: int
    public_key: str
    type: str
    status: str
    created_at: datetime

class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str
    user: User

class RefreshTokenReq(BaseModel):
    refreshToken: str

# Markets
class MarketBase(BaseModel):
    title: str
    description: Optional[str] = None
    category: str
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None

class MarketCreate(MarketBase):
    pass

class Market(MarketBase):
    id: int
    yes_price: float
    no_price: float
    volume: float
    liquidity: float
    is_verified: bool
    is_resolved: bool
    resolution_outcome: Optional[str] = None
    creator_id: Optional[int] = None

class MarketStats(BaseModel):
    market_id: int
    price_history: List[Dict[str, Any]]

# Orders
class OrderCreate(BaseModel):
    marketId: int
    outcome: str # 'YES' or 'NO'
    amount: float

class OrderCashout(BaseModel):
    positionId: int

class Position(BaseModel):
    id: int
    market_id: int
    outcome: str
    shares: float
    avg_price: float
    status: str
    current_value: float # Calculated field
    pnl: float # Calculated field

# Wallet
class WalletBalance(BaseModel):
    total: float
    available: float
    locked: float

class Transaction(BaseModel):
    id: int
    type: str # DEPOSIT, WITHDRAWAL, BET, CASHOUT
    amount: float
    status: str
    market_id: Optional[int] = None
    created_at: datetime

class Deposit(BaseModel):
    amount: float

class Withdrawal(BaseModel):
    amount: float
    address: str

# Comments
class CommentCreate(BaseModel):
    marketId: int
    message: str
    parentId: Optional[int] = None

class Comment(BaseModel):
    id: int
    market_id: int
    user_id: int
    username: str
    message: str
    likes_count: int
    created_at: datetime
    replies: List['Comment'] = []

# Notification
class Notification(BaseModel):
    id: int
    type: str
    title: str
    message: str
    read: bool
    data: Optional[Dict[str, Any]] = None
    created_at: datetime

# Responses
class ResponseSuccess(BaseModel):
    success: bool = True
    data: Optional[Any] = None

class ResponseError(BaseModel):
    success: bool = False
    error: str
