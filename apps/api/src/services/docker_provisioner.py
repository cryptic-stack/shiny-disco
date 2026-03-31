"""Docker provisioner for lab deployment."""

import asyncio
import json
import logging
from pathlib import Path
from typing import Optional

from src.models.database import Lab, LabStatus, LabResource, ResourceType
from src.config.settings import settings

logger = logging.getLogger(__name__)


class DockerProvisioner:
    """Provisioner for Docker-based labs."""

    def __init__(self):
        """Initialize Docker provisioner."""
        pass

    async def launch_lab(
        self,
        lab: Lab,
        compose_bundle_path: str,
    ) -> bool:
        """
        Launch a lab using Docker Compose.
        
        Args:
            lab: Lab object to launch
            compose_bundle_path: Relative path to docker-compose.yml
            
        Returns:
            True if successful
        """
        try:
            compose_file = Path(settings.SCENARIOS_DIR) / compose_bundle_path
            
            if not compose_file.exists():
                logger.error(f"Compose file not found: {compose_file}")
                return False

            # Build docker-compose command
            cmd = [
                "docker-compose",
                "-f", str(compose_file),
                "-p", f"lab-{lab.id}",
                "up", "-d"
            ]
            
            logger.info(f"Starting lab {lab.id} with: {' '.join(cmd)}")
            
            # Execute docker-compose in subprocess
            process = await asyncio.create_subprocess_shell(
                " ".join(cmd),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            
            stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=60)
            
            if process.returncode != 0:
                logger.error(f"Docker-compose failed: {stderr.decode()}")
                return False
            
            logger.info(f"Lab {lab.id} containers started successfully")
            
            # Update lab status
            lab.status = LabStatus.ACTIVE
            return True
            
        except asyncio.TimeoutError:
            logger.error(f"Docker-compose timeout for lab {lab.id}")
            return False
        except Exception as e:
            logger.error(f"Failed to launch lab {lab.id}: {e}")
            return False

    async def reset_lab(
        self,
        lab: Lab,
        compose_bundle_path: str,
    ) -> bool:
        """
        Reset a lab to initial state.
        
        Stops and removes containers, then restarts them.
        """
        try:
            # Stop existing containers
            cmd_down = [
                "docker-compose",
                "-p", f"lab-{lab.id}",
                "down", "-v"
            ]
            
            process = await asyncio.create_subprocess_shell(
                " ".join(cmd_down),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            
            await asyncio.wait_for(process.communicate(), timeout=30)
            logger.info(f"Lab {lab.id} containers stopped")
            
            # Start fresh
            success = await self.launch_lab(lab, compose_bundle_path)
            if success:
                lab.status = LabStatus.ACTIVE
            else:
                lab.status = LabStatus.FAILED
            
            return success
            
        except Exception as e:
            logger.error(f"Failed to reset lab {lab.id}: {e}")
            lab.status = LabStatus.FAILED
            return False

    async def destroy_lab(self, lab: Lab) -> bool:
        """
        Destroy a lab and clean up all resources.
        
        Removes containers, networks, and volumes.
        """
        try:
            cmd = [
                "docker-compose",
                "-p", f"lab-{lab.id}",
                "down", "-v"
            ]
            
            logger.info(f"Destroying lab {lab.id}")
            
            process = await asyncio.create_subprocess_shell(
                " ".join(cmd),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            
            await asyncio.wait_for(process.communicate(), timeout=30)
            
            lab.status = LabStatus.DESTROYED
            logger.info(f"Lab {lab.id} destroyed successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to destroy lab {lab.id}: {e}")
            return False

    async def get_status(self, lab: Lab) -> dict:
        """
        Get lab status including container details.
        
        Returns:
            Dict with lab status, running containers, and networks
        """
        try:
            cmd = [
                "docker-compose",
                "-p", f"lab-{lab.id}",
                "ps", "--format=json"
            ]
            
            process = await asyncio.create_subprocess_shell(
                " ".join(cmd),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            
            stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=10)
            
            if process.returncode == 0:
                try:
                    containers = json.loads(stdout.decode())
                except:
                    containers = []
                
                return {
                    "lab_id": lab.id,
                    "status": "active" if containers else "stopped",
                    "container_count": len(containers),
                    "containers": containers,
                }
            else:
                return {
                    "lab_id": lab.id,
                    "status": "error",
                    "error": stderr.decode(),
                }
                
        except Exception as e:
            logger.error(f"Failed to get lab status: {e}")
            return {
                "lab_id": lab.id,
                "status": "unknown",
                "error": str(e),
            }
