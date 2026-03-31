"""
Proxmox VE Lab Provisioner

Implements the Provisioner protocol for Proxmox VE infrastructure.
Supports VM cloning, snapshots, and lifecycle management.
"""

import asyncio
import json
import logging
from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any, List
import httpx

logger = logging.getLogger(__name__)


class ProxmoxNodeType(str, Enum):
    """Proxmox node types."""
    QEMU = "qemu"
    LXC = "lxc"


class ProxmoxVMStatus(str, Enum):
    """Proxmox VM status values."""
    RUNNING = "running"
    STOPPED = "stopped"
    SUSPENDED = "suspended"
    PAUSED = "paused"


class ProxmoxProvisioner:
    """
    Proxmox VE lab provisioner.
    
    Supports:
    - Cloning VMs from templates
    - Taking and restoring snapshots
    - Starting/stopping VMs
    - Querying VM status
    - Resource tracking
    """

    def __init__(
        self,
        api_url: str,
        user: str,
        password: str,
        realm: str = "pam",
        verify_ssl: bool = True,
        node_name: str = "pve",
    ):
        """
        Initialize Proxmox provisioner.
        
        Args:
            api_url: Proxmox API URL (e.g., https://proxmox.example.com:8006/api2/json)
            user: Proxmox user (e.g., root)
            password: Proxmox password
            realm: User realm (default: pam)
            verify_ssl: Whether to verify SSL certificates
            node_name: Default node name to use for operations
        """
        self.api_url = api_url.rstrip("/")
        self.user = user
        self.password = password
        self.realm = realm
        self.verify_ssl = verify_ssl
        self.node_name = node_name
        self.client: Optional[httpx.AsyncClient] = None
        self._ticket: Optional[str] = None
        self._csrf_token: Optional[str] = None

    async def connect(self) -> None:
        """Establish connection and authenticate with Proxmox."""
        self.client = httpx.AsyncClient(
            verify=self.verify_ssl,
            timeout=30.0,
        )
        await self._authenticate()
        logger.info(f"Connected to Proxmox at {self.api_url}")

    async def disconnect(self) -> None:
        """Close connection."""
        if self.client:
            await self.client.aclose()
            logger.info("Disconnected from Proxmox")

    async def _authenticate(self) -> None:
        """Authenticate and get ticket and CSRF token."""
        auth_url = f"{self.api_url}/access/ticket"
        data = {
            "username": f"{self.user}@{self.realm}",
            "password": self.password,
        }
        
        response = await self.client.post(auth_url, data=data)
        response.raise_for_status()
        
        result = response.json()["data"]
        self._ticket = result["ticket"]
        self._csrf_token = result["csrf"]

    def _get_headers(self) -> Dict[str, str]:
        """Get headers with authentication."""
        headers = {}
        if self._ticket:
            headers["Cookie"] = f"PVEAuthCookie={self._ticket}"
        if self._csrf_token:
            headers["CSRFPreventionToken"] = self._csrf_token
        return headers

    async def _request(
        self,
        method: str,
        endpoint: str,
        data: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Make authenticated request to Proxmox API."""
        url = f"{self.api_url}{endpoint}"
        headers = self._get_headers()
        
        if method.upper() == "GET":
            response = await self.client.get(url, headers=headers)
        elif method.upper() == "POST":
            response = await self.client.post(url, headers=headers, json=data)
        elif method.upper() == "PUT":
            response = await self.client.put(url, headers=headers, json=data)
        elif method.upper() == "DELETE":
            response = await self.client.delete(url, headers=headers)
        else:
            raise ValueError(f"Unsupported HTTP method: {method}")
        
        response.raise_for_status()
        
        result = response.json()
        if isinstance(result, dict) and "data" in result:
            return result["data"]
        return result

    async def launch_lab(
        self,
        lab_id: str,
        template_id: int,
        vm_name: str,
        cores: int = 2,
        memory: int = 2048,
        disk_size: int = 30,
    ) -> Dict[str, Any]:
        """
        Launch a lab by cloning a template VM.
        
        Args:
            lab_id: Lab identifier
            template_id: Template VM ID to clone from
            vm_name: Name for the new VM
            cores: CPU cores
            memory: Memory in MB
            disk_size: Disk size in GB
            
        Returns:
            Lab status with VM details
        """
        try:
            logger.info(f"Launching Proxmox lab {lab_id} from template {template_id}")
            
            # Clone the template
            clone_data = {
                "newid": self._generate_vm_id(lab_id),
                "name": vm_name,
            }
            
            clone_endpoint = f"/nodes/{self.node_name}/qemu/{template_id}/clone"
            clone_result = await self._request("POST", clone_endpoint, clone_data)
            
            upid = clone_result.get("upid")
            new_vmid = clone_result.get("data", {}).get("id")
            
            # Wait for clone to complete
            if upid:
                await self._wait_for_task(upid)
            
            # Resize disk if needed
            if disk_size:
                await self._resize_disk(new_vmid, disk_size)
            
            # Configure resources
            config_data = {
                "cores": cores,
                "memory": memory,
            }
            config_endpoint = f"/nodes/{self.node_name}/qemu/{new_vmid}/config"
            await self._request("PUT", config_endpoint, config_data)
            
            # Start the VM
            start_endpoint = f"/nodes/{self.node_name}/qemu/{new_vmid}/status/start"
            await self._request("POST", start_endpoint)
            
            # Wait for VM to start
            await asyncio.sleep(5)
            
            return {
                "status": "launching",
                "vmid": new_vmid,
                "node": self.node_name,
                "name": vm_name,
                "cores": cores,
                "memory": memory,
                "disk_size": disk_size,
                "launched_at": datetime.utcnow().isoformat(),
            }
        
        except Exception as e:
            logger.error(f"Failed to launch Proxmox lab: {str(e)}")
            raise

    async def reset_lab(self, lab_id: str, resource_ref: str) -> Dict[str, Any]:
        """
        Reset a lab by restoring from snapshot or restarting VM.
        
        Args:
            lab_id: Lab identifier
            resource_ref: VM ID or snapshot reference
            
        Returns:
            Reset status
        """
        try:
            logger.info(f"Resetting Proxmox lab {lab_id}")
            
            # Try to restore from snapshot first
            snapshot_name = f"lab-{lab_id}-baseline"
            vmid = int(resource_ref)
            
            try:
                restore_endpoint = (
                    f"/nodes/{self.node_name}/qemu/{vmid}/snapshot/{snapshot_name}/rollback"
                )
                await self._request("POST", restore_endpoint)
                return {"status": "reset", "method": "snapshot_restore"}
            except Exception as snapshot_err:
                logger.warning(f"Snapshot restore failed: {snapshot_err}, restarting VM")
                # Fall back to restart
                stop_endpoint = f"/nodes/{self.node_name}/qemu/{vmid}/status/stop"
                await self._request("POST", stop_endpoint)
                
                await asyncio.sleep(2)
                
                start_endpoint = f"/nodes/{self.node_name}/qemu/{vmid}/status/start"
                await self._request("POST", start_endpoint)
                
                return {"status": "reset", "method": "vm_restart"}
        
        except Exception as e:
            logger.error(f"Failed to reset Proxmox lab: {str(e)}")
            raise

    async def destroy_lab(self, lab_id: str, resource_ref: str) -> Dict[str, Any]:
        """
        Destroy a lab by deleting the VM.
        
        Args:
            lab_id: Lab identifier
            resource_ref: VM ID to destroy
            
        Returns:
            Destruction status
        """
        try:
            logger.info(f"Destroying Proxmox lab {lab_id}")
            
            vmid = int(resource_ref)
            
            # Stop the VM first
            stop_endpoint = f"/nodes/{self.node_name}/qemu/{vmid}/status/stop"
            try:
                await self._request("POST", stop_endpoint)
                await asyncio.sleep(2)
            except Exception as e:
                logger.warning(f"Stop failed (may already be stopped): {e}")
            
            # Delete the VM
            delete_endpoint = f"/nodes/{self.node_name}/qemu/{vmid}"
            delete_data = {"purge": True}
            await self._request("DELETE", delete_endpoint)
            
            return {
                "status": "destroyed",
                "vmid": vmid,
                "destroyed_at": datetime.utcnow().isoformat(),
            }
        
        except Exception as e:
            logger.error(f"Failed to destroy Proxmox lab: {str(e)}")
            raise

    async def get_status(self, resource_ref: str) -> Dict[str, Any]:
        """
        Get lab status.
        
        Args:
            resource_ref: VM ID
            
        Returns:
            Current status
        """
        try:
            vmid = int(resource_ref)
            status_endpoint = f"/nodes/{self.node_name}/qemu/{vmid}/status/current"
            status_data = await self._request("GET", status_endpoint)
            
            return {
                "status": status_data.get("status", "unknown"),
                "uptime": status_data.get("uptime", 0),
                "cpu": status_data.get("cpu", 0),
                "mem": status_data.get("mem", 0),
                "maxmem": status_data.get("maxmem", 0),
            }
        
        except Exception as e:
            logger.error(f"Failed to get status: {str(e)}")
            raise

    async def _wait_for_task(self, upid: str, timeout: int = 300) -> None:
        """Wait for a Proxmox task to complete."""
        start = datetime.utcnow()
        while (datetime.utcnow() - start).total_seconds() < timeout:
            try:
                task_endpoint = f"/nodes/{self.node_name}/tasks/{upid}/status"
                result = await self._request("GET", task_endpoint)
                
                if result.get("status") == "stopped":
                    if result.get("exitstatus") == "OK":
                        return
                    else:
                        raise Exception(f"Task failed: {result.get('exitstatus')}")
                
                await asyncio.sleep(1)
            
            except Exception as e:
                logger.warning(f"Task check failed: {e}")
                await asyncio.sleep(1)
        
        raise TimeoutError(f"Task {upid} did not complete within {timeout}s")

    async def _resize_disk(self, vmid: int, size_gb: int) -> None:
        """Resize VM disk."""
        try:
            resize_endpoint = f"/nodes/{self.node_name}/qemu/{vmid}/resize"
            resize_data = {
                "disk": "virtio0",
                "size": f"+{size_gb}G",
            }
            await self._request("PUT", resize_endpoint, resize_data)
        except Exception as e:
            logger.warning(f"Disk resize failed: {e}")

    def _generate_vm_id(self, lab_id: str) -> int:
        """Generate a unique Proxmox VM ID from lab ID."""
        # Hash the lab_id to a 5-6 digit number
        hash_val = hash(lab_id) & 0x3FFFF
        return 100 + (hash_val % 9900)

    async def create_snapshot(self, resource_ref: str, snapshot_name: str) -> None:
        """Create a snapshot of a VM."""
        try:
            vmid = int(resource_ref)
            snapshot_endpoint = f"/nodes/{self.node_name}/qemu/{vmid}/snapshot"
            snapshot_data = {"snapname": snapshot_name}
            await self._request("POST", snapshot_endpoint, snapshot_data)
        except Exception as e:
            logger.error(f"Failed to create snapshot: {e}")
            raise

    async def list_nodes(self) -> List[Dict[str, Any]]:
        """List available Proxmox nodes."""
        try:
            nodes_endpoint = "/nodes"
            return await self._request("GET", nodes_endpoint)
        except Exception as e:
            logger.error(f"Failed to list nodes: {e}")
            raise
