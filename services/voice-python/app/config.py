from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path


class Settings(BaseSettings):
    app_name: str = "voice-python-service"
    environment: str = "dev"
    openai_api_key: str = ""
    pinecone_api_key: str = ""
    pinecone_index: str = ""

    model_config = SettingsConfigDict(
        # Look for .env file in the services/voice-python directory
        env_file=Path(__file__).parent.parent / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        # Also read from environment variables
        env_prefix="",
    )


settings = Settings()