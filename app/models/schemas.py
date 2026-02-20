
from pydantic import BaseModel, EmailStr, field_validator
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
    privy_wallet_id: Optional[str] = None
    is_active: Optional[bool] = True
    created_at: datetime

    class Config:
        from_attributes = True

class SignerCreate(BaseModel):
    public_key: str
    type: str = "SOLANA"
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
    outcome: str
    amount: float

    @field_validator("amount")
    @classmethod
    def amount_must_be_positive(cls, v):
        if v <= 0:
            raise ValueError("Amount must be positive")
        return v

    @field_validator("outcome")
    @classmethod
    def outcome_must_be_valid(cls, v):
        if v.upper() not in ("YES", "NO"):
            raise ValueError("Outcome must be YES or NO")
        return v.upper()

class OrderCashout(BaseModel):
    positionId: int

class Position(BaseModel):
    id: int
    market_id: int
    outcome: str
    shares: float
    avg_price: float
    status: str
    current_value: float
    pnl: float

# Wallet
class WalletBalance(BaseModel):
    total: float
    available: float
    locked: float

class Transaction(BaseModel):
    id: int
    type: str
    amount: float
    status: str
    market_id: Optional[int] = None
    created_at: datetime

class Deposit(BaseModel):
    amount: float

    @field_validator("amount")
    @classmethod
    def amount_must_be_positive(cls, v):
        if v <= 0:
            raise ValueError("Amount must be positive")
        return v

class Withdrawal(BaseModel):
    amount: float
    address: str

    @field_validator("amount")
    @classmethod
    def amount_must_be_positive(cls, v):
        if v <= 0:
            raise ValueError("Amount must be positive")
        return v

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

# Recommendations
class SwipeEvent(BaseModel):
    market_id: int
    direction: str

    @field_validator("direction")
    @classmethod
    def direction_must_be_valid(cls, v):
        if v not in ("yes", "no", "skip"):
            raise ValueError("Direction must be yes, no, or skip")
        return v

class SwipeBatchRequest(BaseModel):
    events: List[SwipeEvent]

class RecommendationResponse(BaseModel):
    markets: List[Dict[str, Any]]
    strategy: str

# Responses
class ResponseSuccess(BaseModel):
    success: bool = True
    data: Optional[Any] = None

class ResponseError(BaseModel):
    success: bool = False
    error: str
