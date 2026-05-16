# 🤖 AI-ASSISTED: Configuration module generated with Claude 3.5 Sonnet
# Prompt: "Generate a secure Pydantic BaseSettings configuration class for a FastAPI production system with JWT, database, CORS, and environment-based secrets"

from pydantic_settings import BaseSettings
from typing import List
import os

class Settings(BaseSettings):
    """
    Production-ready configuration using Pydantic BaseSettings.
    All secrets loaded from environment variables (.env file).
    
    🤖 AI Generation: Claude generated secure BaseSettings pattern with:
    - Environment variable binding
    - Type validation
    - Default values for development
    - Security best practices
    """
    
    # === Security Settings ===
    JWT_SECRET_KEY: str = os.getenv(
        "JWT_SECRET_KEY", 
        "change-me-in-production-with-at-least-32-characters"
    )
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30  # Short TTL for security
    
    # === Database Settings ===
    DATABASE_URL: str = "sqlite:///./production_ai.db"
    SQLALCHEMY_ECHO: bool = False  # Never log SQL in production
    
    # === CORS Settings (AI-Generated) ===
    # 🤖 Claude suggested: Always use explicit CORS origins, never "*"
    CORS_ORIGINS: List[str] = [
        "http://localhost:8002",
        "http://127.0.0.1:8002",
    ]
    
    # === Rate Limiting Settings ===
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_WINDOW: int = 60
    
    # === Logging Settings ===
    LOG_LEVEL: str = "INFO"
    
    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()
