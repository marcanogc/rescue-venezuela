"""
Configuration module using environment variables
"""

from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # App
    APP_NAME: str = "Rescate Venezuela"
    DEBUG: bool = True

    # Database
    DATABASE_URL: str = "sqlite:///./rescate_venezuela.db"
    SUPABASE_URL: Optional[str] = None
    SUPABASE_KEY: Optional[str] = None
    SUPABASE_SERVICE_KEY: Optional[str] = None

    # Telegram
    TELEGRAM_BOT_TOKEN: Optional[str] = None

    # JWT
    JWT_SECRET: str = "super-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION_HOURS: int = 24

    # Google OAuth
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""

    # CORS
    CORS_ORIGINS: str = "*"

    # AI provider
    AI_PROVIDER: str = "nvidia"  # nvidia | ollama
    OLLAMA_HOST: str = "http://localhost:11434"
    AI_MODEL: str = "llama3.2"

    # NVIDIA NIM / API Catalog
    NVIDIA_API_KEY: Optional[str] = None
    NVIDIA_BASE_URL: str = "https://integrate.api.nvidia.com/v1"
    NVIDIA_MODEL: str = "meta/llama-3.1-70b-instruct"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()