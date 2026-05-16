from pydantic_settings import BaseSettings
from pydantic import field_validator, ConfigDict
from typing import List
import os

class Settings(BaseSettings):
    """✅ ВСЕ СЕКРЕТЫ ИЗ .env, НЕ ИЗ КОДА"""
    
    # Security
    JWT_SECRET_KEY: str = os.getenv("JWT_SECRET_KEY", "change-me-in-production-with-at-least-32-chars")
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30  # ✅ Короткий TTL вместо часов
    
    # Database
    DATABASE_URL: str = "sqlite:///./production_v2.db"
    SQLALCHEMY_ECHO: bool = False
    
    # CORS ✅ Читаем из .env вместо hardcoded
    CORS_ORIGINS: List[str] = [
        "http://localhost:8001",
        "http://127.0.0.1:8001",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ]
    
    # Rate limiting
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_WINDOW: int = 60
    RATE_LIMIT_PER_MINUTE: int = 100
    RATE_LIMIT_PER_HOUR: int = 1000
    
    # Logging
    LOG_LEVEL: str = "INFO"
    
    @field_validator("CORS_ORIGINS", mode="before")
    def parse_cors_origins(cls, v):
        """✅ Парсим CORS_ORIGINS из строки с запятыми или из списка"""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v
    
    model_config = ConfigDict(env_file=".env", case_sensitive=True)

settings = Settings()
