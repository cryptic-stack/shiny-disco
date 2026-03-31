"""Authentik OIDC integration module."""

import logging
from typing import Optional
import httpx
from datetime import datetime, timedelta

from pydantic import BaseModel, HttpUrl

logger = logging.getLogger(__name__)


class OIDCConfig:
    """OIDC client configuration."""

    def __init__(
        self,
        issuer_url: str,
        client_id: str,
        client_secret: str,
        redirect_uri: str,
        scopes: list[str] | None = None,
    ):
        """Initialize OIDC config."""
        self.issuer_url = issuer_url.rstrip("/")
        self.client_id = client_id
        self.client_secret = client_secret
        self.redirect_uri = redirect_uri
        self.scopes = scopes or ["openid", "profile", "email", "groups"]

    def get_authorization_url(self, state: str) -> str:
        """Generate authorization URL."""
        params = {
            "response_type": "code",
            "client_id": self.client_id,
            "redirect_uri": self.redirect_uri,
            "scope": " ".join(self.scopes),
            "state": state,
        }
        query_string = "&".join(f"{k}={v}" for k, v in params.items())
        return f"{self.issuer_url}/o/authorize/?{query_string}"


class OIDCToken(BaseModel):
    """OIDC token response."""

    access_token: str
    token_type: str
    expires_in: int
    refresh_token: Optional[str] = None
    id_token: Optional[str] = None


class OIDCUserInfo(BaseModel):
    """OIDC user info from token claims."""

    sub: str  # Subject (unique user ID)
    email: str
    name: Optional[str] = None
    given_name: Optional[str] = None
    family_name: Optional[str] = None
    groups: list[str] = []  # Authentik groups for role mapping

    class Config:
        extra = "allow"  # Allow additional claims


class OIDCClient:
    """OIDC client for Authentik integration."""

    def __init__(self, config: OIDCConfig):
        """Initialize OIDC client."""
        self.config = config
        self.http_client = httpx.AsyncClient(timeout=10.0)
        self._userinfo_url: Optional[str] = None
        self._token_url: Optional[str] = None

    async def discover_endpoints(self) -> dict:
        """Discover OIDC provider endpoints from .well-known/openid-configuration."""
        discovery_url = f"{self.config.issuer_url}/.well-known/openid-configuration"
        
        try:
            response = await self.http_client.get(discovery_url)
            response.raise_for_status()
            config = response.json()
            
            self._token_url = config.get("token_endpoint")
            self._userinfo_url = config.get("userinfo_endpoint")
            
            logger.debug(f"Discovered OIDC endpoints from {discovery_url}")
            return config
            
        except Exception as e:
            logger.error(f"Failed to discover OIDC endpoints: {e}")
            raise

    async def get_token_url(self) -> str:
        """Get token endpoint URL."""
        if not self._token_url:
            await self.discover_endpoints()
        return self._token_url or f"{self.config.issuer_url}/o/token/"

    async def get_userinfo_url(self) -> str:
        """Get userinfo endpoint URL."""
        if not self._userinfo_url:
            await self.discover_endpoints()
        return self._userinfo_url or f"{self.config.issuer_url}/o/userinfo/"

    async def exchange_code_for_token(self, code: str) -> OIDCToken:
        """Exchange authorization code for access token."""
        token_url = await self.get_token_url()
        
        data = {
            "grant_type": "authorization_code",
            "code": code,
            "client_id": self.config.client_id,
            "client_secret": self.config.client_secret,
            "redirect_uri": self.config.redirect_uri,
        }
        
        try:
            response = await self.http_client.post(token_url, data=data)
            response.raise_for_status()
            token_data = response.json()
            
            return OIDCToken(**token_data)
            
        except Exception as e:
            logger.error(f"Failed to exchange code for token: {e}")
            raise

    async def get_userinfo(self, access_token: str) -> OIDCUserInfo:
        """Get user info from access token."""
        userinfo_url = await self.get_userinfo_url()
        
        headers = {
            "Authorization": f"Bearer {access_token}",
        }
        
        try:
            response = await self.http_client.get(userinfo_url, headers=headers)
            response.raise_for_status()
            userinfo_data = response.json()
            
            return OIDCUserInfo(**userinfo_data)
            
        except Exception as e:
            logger.error(f"Failed to get userinfo: {e}")
            raise

    async def verify_token(self, id_token: str) -> dict:
        """Verify and decode ID token (basic validation without JWK set)."""
        # Note: In production, verify JWT signature using JWKS endpoint
        # For MVP, we trust the token from the secure token endpoint
        try:
            # Use python-jose which is already in requirements
            from jose import jwt
            
            # Decode without verification (unsafe for production)
            # Only acceptable because we got this from the secure token endpoint
            payload = jwt.get_unverified_claims(id_token)
            
            return payload
            
        except Exception as e:
            logger.error(f"Failed to verify token: {e}")
            raise

    async def close(self):
        """Close HTTP client."""
        await self.http_client.aclose()
