
from pydantic_settings import BaseSettings
from typing import List

class Settings(BaseSettings):
    PROJECT_NAME: str = "Prediction App"
    API_V1_STR: str = "/api"

    # Auth
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Privy
    PRIVY_APP_ID: str = ""
    PRIVY_APP_SECRET: str = ""

    # DFlow
    DFLOW_API_KEY: str = ""
    DFLOW_BASE_URL: str = "https://b.quote-api.dflow.net"

    # Server
    PORT: int = 3000

    # App defaults
    INITIAL_WALLET_BALANCE: float = 1000.0
    DEFAULT_MARKET_PRICE: float = 0.5
    MAX_PAGINATION_LIMIT: int = 100
    CORS_ALLOWED_ORIGINS: List[str] = ["*"]

    class Config:
        env_file = ".env"

settings = Settings()
