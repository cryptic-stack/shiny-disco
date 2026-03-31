"""Main FastAPI application."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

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

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.app_url] if settings.app_env == "development" else ["*"],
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
