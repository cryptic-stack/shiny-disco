"""Worker configuration."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Worker settings."""

    app_env: str = "development"
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "cyber_range"
    postgres_user: str = "cyber_range"
    postgres_password: str = "changeme"
    redis_url: str = "redis://localhost:6379/0"
    worker_concurrency: int = 4
    worker_timeout: int = 300
    worker_log_level: str = "debug"
    netbird_api_url: str = ""
    netbird_token: str = ""
    labs_base_dir: str = "/app/labs"
    scenarios_dir: str = "/app/scenarios"

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
