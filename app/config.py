import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from .env file."""
    
    serpapi_api_key: str = Field(
        default="",
        validation_alias="SERPAPI_API_KEY",
        description="API key for SerpAPI service"
    )
    
    groq_api_key: Optional[str] = Field(
        default=None,
        validation_alias="GROQ_API_KEY",
        description="API key for Groq LLM service"
    )

    langsmith_api_key: Optional[str] = Field(
        default=None,
        validation_alias="LANGSMITH_API_KEY",
        description="API key for LangSmith tracing"
    )

    langsmith_project: str = Field(
        default="finbot-lecture-code-observability",
        validation_alias="LANGSMITH_PROJECT",
        description="LangSmith project name for traces"
    )

    langsmith_tracing: bool = Field(
        default=False,
        validation_alias="LANGSMITH_TRACING",
        description="Enable or disable LangSmith tracing"
    )

    database_url: str = Field(
        default="sqlite:///./chat.db",
        validation_alias="DATABASE_URL",
        description="Database URL for storing threads and messages"
    )

    model_config = SettingsConfigDict(
        env_file=(".env", "app/.env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    def apply_langsmith_env(self) -> None:
        """Apply LangSmith-related environment variables from settings."""
        if not self.langsmith_api_key:
            # Disable tracing if API key is not provided
            os.environ["LANGSMITH_TRACING"] = "false"
            os.environ.pop("LANGSMITH_API_KEY", None)
            return

        os.environ["LANGSMITH_TRACING"] = "true" if self.langsmith_tracing else "false"
        os.environ["LANGSMITH_PROJECT"] = self.langsmith_project
        os.environ["LANGSMITH_API_KEY"] = self.langsmith_api_key
        
       
# Create a global settings instance
settings = Settings()
