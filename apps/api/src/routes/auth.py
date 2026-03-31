"""Authentication routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.database import get_db_session
from src.schemas.schema import CurrentUserResponse, LoginResponse, LogoutResponse
from src.services.auth_service import AuthService
from src.services.audit_service import AuditService

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.get("/login", response_model=LoginResponse)
async def login_handler() -> LoginResponse:
    """
    Initiate OIDC login flow.

    Redirects to Authentik for authentication.
    """
    # TODO: Implement OIDC redirect
    return LoginResponse(redirect_url="https://auth.localhost/oauth/authorize")


@router.get("/callback")
async def oidc_callback(
    code: str,
    state: str,
    db: AsyncSession = Depends(get_db_session),
) -> dict:
    """
    Handle OIDC callback from Authentik.

    Exchanges authorization code for tokens.
    """
    # TODO: Implement OIDC token exchange and user creation
    return {"status": "callback received", "code": code}


@router.post("/logout", response_model=LogoutResponse)
async def logout_handler() -> LogoutResponse:
    """Log out current user."""
    # TODO: Implement session invalidation
    return LogoutResponse()


@router.get("/me", response_model=CurrentUserResponse)
async def get_current_user() -> CurrentUserResponse:
    """Get current authenticated user."""
    # TODO: Extract from session and return current user
    # This requires auth middleware to be implemented
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Not authenticated",
    )
