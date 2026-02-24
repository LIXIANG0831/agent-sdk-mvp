"""Application configuration using pydantic-settings."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # API Configuration
    anthropic_api_key: str
    anthropic_base_url: str = "https://api.anthropic.com"
    model_name: str = "claude-sonnet-4-5-20250929"

    # Workspace Configuration
    workspace_base_dir: str = "./workspaces"

    # Logging Configuration
    log_level: str = "INFO"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )


# Global settings instance
settings = Settings()