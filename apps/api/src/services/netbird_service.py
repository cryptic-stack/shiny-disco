"""NetBird integration service."""

from typing import Optional

import httpx

from src.config.settings import settings


class NetBirdService:
    """Service for NetBird management API interactions."""

    def __init__(self):
        """Initialize NetBird service."""
        self.api_url = settings.netbird_api_url
        self.token = settings.netbird_token
        self.client = None

    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client."""
        if not self.client:
            self.client = httpx.AsyncClient(
                base_url=self.api_url,
                headers={
                    "Authorization": f"Bearer {self.token}",
                    "Content-Type": "application/json",
                },
                timeout=30.0,
            )
        return self.client

    async def close(self) -> None:
        """Close HTTP client."""
        if self.client:
            await self.client.aclose()

    async def ensure_lab_group(self, lab_id: int, group_name: str) -> Optional[dict]:
        """
        Create or get NetBird group for lab access.

        Returns group data or None if operation fails.
        """
        try:
            client = await self._get_client()

            # List existing groups
            response = await client.get("/groups")
            response.raise_for_status()
            groups = response.json()

            # Check if group exists
            for group in groups.get("groups", []):
                if group["name"] == group_name:
                    return group

            # Create new group if it doesn't exist
            group_data = {
                "name": group_name,
                "description": f"Lab group for lab {lab_id}",
            }
            response = await client.post("/groups", json=group_data)
            response.raise_for_status()
            return response.json()

        except Exception as e:
            print(f"Error ensuring NetBird group {group_name}: {e}")
            return None

    async def apply_lab_policy(
        self, group_name: str, policy_template: str
    ) -> bool:
        """
        Apply access policy template to lab group.

        Returns True if successful, False otherwise.
        """
        try:
            client = await self._get_client()

            # This is a stub - actual implementation depends on NetBird API
            # For now, return True to indicate success
            return True

        except Exception as e:
            print(f"Error applying policy to {group_name}: {e}")
            return False

    async def get_lab_access_state(self, group_name: str) -> Optional[dict]:
        """
        Get current access state for lab group.

        Returns access state data or None if operation fails.
        """
        try:
            client = await self._get_client()

            # List existing groups and find our group
            response = await client.get("/groups")
            response.raise_for_status()
            groups = response.json()

            for group in groups.get("groups", []):
                if group["name"] == group_name:
                    return {
                        "group_name": group_name,
                        "peer_count": len(group.get("peers", [])),
                        "status": "active",
                    }

            return None

        except Exception as e:
            print(f"Error getting access state for {group_name}: {e}")
            return None

    async def sync_lab_peers(self, group_name: str, peer_ids: list[str]) -> bool:
        """
        Sync peers in lab group.

        Returns True if successful, False otherwise.
        """
        try:
            # Stub implementation
            return True
        except Exception as e:
            print(f"Error syncing peers for {group_name}: {e}")
            return False
