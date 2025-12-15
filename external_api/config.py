import os
from typing import Optional
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Settings:
    """Application settings and configuration"""
    
    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", "postgresql://user:password@localhost:5432/founder_platform")
    
    # Redis
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    
    # API Configuration
    API_SECRET_KEY: str = os.getenv("API_SECRET_KEY", "your-secret-key-here")
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    
    # Rate Limiting
    DEFAULT_RATE_LIMIT_PER_MINUTE: int = int(os.getenv("DEFAULT_RATE_LIMIT_PER_MINUTE", "100"))
    DEFAULT_RATE_LIMIT_PER_HOUR: int = int(os.getenv("DEFAULT_RATE_LIMIT_PER_HOUR", "1000"))
    
    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    
    # External Services
    OPENAI_API_KEY: Optional[str] = os.getenv("OPENAI_API_KEY")
    
    # Security
    ALLOWED_HOSTS: list = [
        "api.jobhelper.com",
        "external-api.jobhelper.com",
        "localhost",
        "127.0.0.1"
    ]
    
    # CORS Origins
    CORS_ORIGINS: list = [
        "https://me.inc",
        "https://api.me.inc",
        "http://localhost:3000",
        "http://localhost:3001",
    ]

# Global settings instance
settings = Settings()