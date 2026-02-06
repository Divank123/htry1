from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import SecretStr
from pathlib import Path
import os

class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "sqlite:///./honeypot.db"
    
    # App security (add these to match your env/app.py)
    SECRET_KEY: SecretStr = SecretStr("your-secret-key-change-this")
    JWT_SECRET_KEY: SecretStr = SecretStr("change_this_secret_key")  # Matches error
    
    # Flask (add to avoid FLASK_ENV error)
    FLASK_ENV: str = "development"
    
    # Other settings
    DEBUG: bool = True
    CORS_ORIGINS: str = "http://localhost:3000"
    UPLOAD_FOLDER: str = str(Path(__file__).parent.parent / "uploads")
    MAX_BOOK_SIZE: int = 52428800
    MAX_COVER_SIZE: int = 5242880
    BASE_DIR: Path = Path(__file__).parent.parent
    DATABASE_PATH: Path = BASE_DIR / "honeypot.db"
    
    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"  # Key: Ignores undefined .env vars like extras
    )

settings = Settings()

# Backwards compatibility (your app.py expects Config)
Config = settings
