"""
Configuration settings for TRACE-UG Analytics Platform
"""

from pydantic_settings import BaseSettings
from typing import Optional
import os

class Settings(BaseSettings):
    """Application settings"""
    
    # Database settings
    database_url: str = "postgresql://trace_user:trace_password@localhost:5432/trace_ug"
    
    # Redis settings
    redis_url: str = "redis://localhost:6379"
    
    # DHIS2 API settings
    dhis2_api_url: str = "http://localhost:8080/api"
    dhis2_username: str = "admin"
    dhis2_password: str = "district"
    
    # Security settings
    secret_key: str = "your-secret-key-change-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    
    # Application settings
    app_name: str = "TRACE-UG Analytics Platform"
    debug: bool = True
    environment: str = "development"
    
    # Monitoring settings
    enable_metrics: bool = True
    metrics_port: int = 9090
    
    class Config:
        env_file = ".env"
        case_sensitive = False

# Global settings instance
settings = Settings()

# Environment-specific overrides
if os.getenv("ENVIRONMENT") == "production":
    settings.debug = False
    settings.environment = "production"