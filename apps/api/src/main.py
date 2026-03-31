"""Main FastAPI application."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware

from src.config.settings import settings
from src.routes import auth, health, labs, scenarios

# Create FastAPI app
app = FastAPI(
    title="Cyber Range Portal API",
    description="Control plane for isolated cybersecurity labs",
    version="0.1.0",
    openapi_url="/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Session middleware for OIDC state and user sessions
app.add_middleware(
    SessionMiddleware,
    secret_key=settings.SESSION_SECRET,
    max_age=86400 * 7,  # 7 days
    https_only=settings.app_env == "production",
    same_site="lax",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.APP_URL] if settings.app_env == "development" else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health.router)
app.include_router(auth.router)
app.include_router(scenarios.router)
app.include_router(labs.router)


@app.get("/", tags=["root"])
async def root() -> dict:
    """Root endpoint."""
    return {
        "name": "Cyber Range Portal API",
        "version": "0.1.0",
        "docs": "/docs",
        "environment": settings.app_env,
    }
