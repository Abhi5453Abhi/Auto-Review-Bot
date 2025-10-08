from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # GitHub Configuration
    github_token: str
    github_webhook_secret: Optional[str] = None
    
    # Claude AI Configuration
    anthropic_api_key: str
    
    # Server Configuration
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False
    
    # Review Configuration
    max_files_to_analyze: int = 20
    max_file_size_kb: int = 500
    review_model: str = "claude-3-5-sonnet-20241022"
    
    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()

