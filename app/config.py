"""Application configuration."""
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings."""
    
    # MongoDB settings
    mongodb_url: str = "mongodb://localhost:27017"
    mongodb_database: str = "human_digital_twin"
    
    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
