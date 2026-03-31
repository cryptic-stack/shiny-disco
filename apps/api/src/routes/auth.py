"""Authentication routes with OIDC integration."""

import logging
import secrets
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException, status, Request, Response
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.settings import settings
from src.db.database import get_db_session
from src.middleware.dependencies import get_current_user
from src.models.database import User
from src.schemas.schema import CurrentUserResponse, LoginResponse, LogoutResponse
from src.services.auth_service import AuthService
from src.services.audit_service import AuditService

# Add packages to path
import sys
from pathlib import Path

packages_path = Path(__file__).parent.parent.parent / "packages"
if str(packages_path) not in sys.path:
    sys.path.insert(0, str(packages_path))

from auth.oidc_client import OIDCClient, OIDCConfig

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


def get_oidc_client() -> OIDCClient:
    """Get OIDC client instance."""
    config = OIDCConfig(
        issuer_url=settings.OIDC_ISSUER_URL,
        client_id=settings.OIDC_CLIENT_ID,
        client_secret=settings.OIDC_CLIENT_SECRET,
        redirect_uri=settings.OIDC_REDIRECT_URI,
    )
    return OIDCClient(config)


@router.get("/login")
async def login_handler(request: Request) -> RedirectResponse:
    """
    Initiate OIDC login flow.

    Generates state token and redirects to Authentik for authentication.
    """
    if not settings.OIDC_ISSUER_URL:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="OIDC not configured. Set OIDC_ISSUER_URL environment variable.",
        )

    # Generate state token for CSRF protection
    state = secrets.token_urlsafe(32)
    
    # Store state in session (use simple approach for MVP)
    request.session["oidc_state"] = state

    # Get OIDC client and authorization URL
    client = get_oidc_client()
    auth_url = client.config.get_authorization_url(state)

    logger.debug(f"Initiating OIDC login, state={state}")

    return RedirectResponse(url=auth_url, status_code=status.HTTP_302_FOUND)


@router.get("/callback")
async def oidc_callback(
    code: str,
    state: str,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db_session),
) -> RedirectResponse:
    """
    Handle OIDC callback from Authentik.

    Exchanges authorization code for tokens, creates/updates user, and logs in.
    """
    # Verify state token
    session_state = request.session.get("oidc_state")
    if not session_state or session_state != state:
        logger.warning(f"State mismatch: {session_state} != {state}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid state token",
        )

    try:
        # Exchange code for token
        client = get_oidc_client()
        token = await client.exchange_code_for_token(code)
        logger.debug(f"Exchanged code for token")

        # Get user info
        userinfo = await client.get_userinfo(token.access_token)
        logger.debug(f"Got userinfo: {userinfo.email}")

        # Create or update user
        auth_service = AuthService(db)
        user = await auth_service.get_or_create_user(
            oidc_sub=userinfo.sub,
            email=userinfo.email,
            display_name=userinfo.name or userinfo.email,
            groups=userinfo.groups,
        )
        
        await db.commit()

        # Log audit event
        audit_service = AuditService(db)
        await audit_service.log_event(
            actor_user_id=user.id,
            event_type="user_login",
            target_type="user",
            target_id=user.id,
            metadata={"email": user.email, "groups": userinfo.groups},
        )
        
        await db.commit()

        # Set session cookie with user ID
        request.session["user_id"] = user.id
        request.session["oidc_sub"] = userinfo.sub

        logger.info(f"User {user.email} logged in successfully")

        # Redirect to dashboard
        return RedirectResponse(
            url=f"{settings.APP_URL}/dashboard",
            status_code=status.HTTP_302_FOUND,
        )

    except Exception as e:
        logger.error(f"OIDC callback error: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Authentication failed: {str(e)}",
        )
    finally:
        await client.close()


@router.post("/logout", response_model=LogoutResponse)
async def logout_handler(
    request: Request,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
) -> LogoutResponse:
    """
    Log out current user.

    Clears session and logs logout event.
    """
    # Log audit event
    audit_service = AuditService(db)
    await audit_service.log_event(
        actor_user_id=current_user.id,
        event_type="user_logout",
        target_type="user",
        target_id=current_user.id,
    )
    await db.commit()

    # Clear session
    request.session.clear()

    logger.info(f"User {current_user.email} logged out")

    return LogoutResponse(message="Successfully logged out")


@router.get("/me", response_model=CurrentUserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
) -> CurrentUserResponse:
    """
    Get current authenticated user with roles.

    Returns user details and assigned roles.
    """
    auth_service = AuthService(db)
    roles = await auth_service.get_user_roles(current_user.id)

    return CurrentUserResponse(
        id=current_user.id,
        email=current_user.email,
        display_name=current_user.display_name,
        roles=roles,
        is_active=current_user.is_active,
    )
    # This requires auth middleware to be implemented
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Not authenticated",
    )
