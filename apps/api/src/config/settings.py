"""Configuration management for Cyber Range API."""

from typing import Literal

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # App
    app_env: Literal["development", "staging", "production"] = "development"
    app_url: str = "http://localhost:3000"
    api_url: str = "http://localhost:8000"
    log_level: str = "debug"

    # Database
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "cyber_range"
    postgres_user: str = "cyber_range"
    postgres_password: str = "changeme"
    postgres_pool_size: int = 20
    postgres_max_overflow: int = 40

    # Redis
    redis_url: str = "redis://localhost:6379/0"
    redis_cache_db: int = 1

    # OIDC / Authentik
    oidc_issuer_url: str = ""
    oidc_client_id: str = ""
    oidc_client_secret: str = ""
    oidc_redirect_uri: str = "http://localhost:8000/api/v1/auth/callback"
    oidc_scopes: str = "openid profile email groups"

    # Role Mapping
    role_map_admin: str = "range-admin"
    role_map_instructor: str = "instructor"
    role_map_student: str = "student"

    # NetBird
    netbird_api_url: str = ""
    netbird_token: str = ""
    netbird_management_url: str = ""

    # Labs
    labs_base_dir: str = "/app/labs"
    scenarios_dir: str = "/app/scenarios"
    labs_ttl_minutes: int = 480

    # Session
    session_secret: str = "change-me-to-random-secret-min-32-chars"
    session_cookie_secure: bool = False
    session_cookie_httponly: bool = True
    session_cookie_samesite: str = "lax"
    session_timeout_minutes: int = 480

    # Worker
    worker_concurrency: int = 4
    worker_timeout: int = 300
    worker_log_level: str = "debug"

    # Docker
    docker_host: str = "unix:///var/run/docker.sock"

    # Feature Flags
    enable_netbird_sync: bool = True
    enable_proxmox: bool = False
    enable_labs: bool = True

    class Config:
        env_file = ".env"
        case_sensitive = False


def get_settings() -> Settings:
    """Get application settings."""
    return Settings()


settings = get_settings()
