"""
Configuration settings for the FastAPI application.
"""
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Settings:
    # Database settings
    MONGO_URI: str = os.getenv("MONGO_URI", "mongodb://localhost:27017")
    DATABASE_NAME: str = os.getenv("DATABASE_NAME", "paper_trading")
    
    # Security settings
    JWT_SECRET_KEY: str = os.getenv("JWT_SECRET_KEY", "your-secret-key-here")
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
    
    # Application settings
    APP_NAME: str = os.getenv("APP_NAME", "Paper Trading API")
    DEBUG: bool = os.getenv("DEBUG", "False").lower() == "true"
    
    # Market Data settings
    FINNHUB_TOKEN: str = os.getenv("FINNHUB_TOKEN", "")
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    REDIS_SIZE: int = int(os.getenv("REDIS_SIZE", "10000"))
    UPDATE_INTERVAL: int = int(os.getenv("UPDATE_INTERVAL", "5"))

settings = Settings()
