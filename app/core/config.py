
from pydantic_settings import BaseSettings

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

    class Config:
        env_file = ".env"

settings = Settings()
