"""
Scenario loader - reads scenario YAML files and ingests into database.
"""
import json
import logging
from pathlib import Path
from typing import Any, Optional

import yaml
from pydantic import BaseModel, Field, ValidationError

logger = logging.getLogger(__name__)


class FlagSpec(BaseModel):
    """Flag definition in scenario."""
    key: str
    value_hash: str
    points: int = 100


class HintSpec(BaseModel):
    """Hint definition in scenario."""
    title: str
    content: str
    sort_order: int


class ScenarioVersionSpec(BaseModel):
    """Version-specific configuration."""
    version: int = 1
    runtime_type: str = Field(default="docker", description="docker, proxmox, ansible")
    proxmox_template: Optional[str] = None
    compose_bundle_path: Optional[str] = None
    ansible_bundle_path: Optional[str] = None
    netbird_policy_template: Optional[str] = None
    config_json: dict[str, Any] = Field(default_factory=dict)


class ScenarioMetadata(BaseModel):
    """Scenario YAML structure."""
    slug: str = Field(description="Unique scenario identifier")
    title: str
    description: str
    difficulty: str = Field(default="medium", pattern="^(beginner|easy|medium|hard|expert)$")
    launch_type: str = Field(default="docker", pattern="^(docker|proxmox|kubernetes|hybrid)$")
    provisioner_type: str = Field(default="docker", pattern="^(docker|proxmox|ansible)$")
    estimated_minutes: int = 60
    tags: list[str] = Field(default_factory=list)
    ttl_minutes: Optional[int] = None
    enabled: bool = True
    
    # Version-specific config
    version: ScenarioVersionSpec = Field(default_factory=ScenarioVersionSpec)


class ScenarioBundle:
    """Complete loaded scenario including assets and definitions."""
    
    def __init__(
        self,
        scenario_dir: Path,
        metadata: ScenarioMetadata,
        flags: list[FlagSpec],
        hints: dict[str, str],  # {filename: content}
    ):
        self.scenario_dir = scenario_dir
        self.metadata = metadata
        self.flags = flags
        self.hints = hints
    
    @classmethod
    def load_from_directory(cls, scenario_dir: Path) -> "ScenarioBundle":
        """Load scenario from directory (scenario.yaml + assets)."""
        scenario_yaml = scenario_dir / "scenario.yaml"
        
        if not scenario_yaml.exists():
            raise FileNotFoundError(f"No scenario.yaml in {scenario_dir}")
        
        # Load metadata
        with open(scenario_yaml) as f:
            raw_metadata = yaml.safe_load(f) or {}
        
        try:
            metadata = ScenarioMetadata(**raw_metadata)
        except ValidationError as e:
            raise ValueError(f"Invalid scenario.yaml in {scenario_dir}: {e}")
        
        # Load flags
        flags = cls._load_flags(scenario_dir, metadata.slug)
        
        # Load hints
        hints = cls._load_hints(scenario_dir)
        
        return cls(scenario_dir, metadata, flags, hints)
    
    @staticmethod
    def _load_flags(scenario_dir: Path, scenario_slug: str) -> list[FlagSpec]:
        """Load flags from flags.json."""
        flags_file = scenario_dir / "flags.json"
        if not flags_file.exists():
            logger.warning(f"No flags.json in {scenario_dir}")
            return []
        
        with open(flags_file) as f:
            flags_data = json.load(f)
        
        flags = []
        if isinstance(flags_data, list):
            for flag in flags_data:
                try:
                    flags.append(FlagSpec(**flag))
                except ValidationError as e:
                    logger.error(f"Invalid flag in {scenario_slug}: {e}")
        
        return flags
    
    @staticmethod
    def _load_hints(scenario_dir: Path) -> dict[str, str]:
        """Load hints from hints/ directory."""
        hints_dir = scenario_dir / "hints"
        hints = {}
        
        if not hints_dir.exists():
            return hints
        
        for hint_file in sorted(hints_dir.glob("*.md")):
            with open(hint_file) as f:
                hints[hint_file.stem] = f.read()
        
        return hints


class ScenarioLoader:
    """Load all scenarios from directory tree."""
    
    def __init__(self, scenarios_root: Path):
        self.scenarios_root = Path(scenarios_root)
        if not self.scenarios_root.exists():
            raise FileNotFoundError(f"Scenarios root not found: {scenarios_root}")
    
    def load_all(self) -> dict[str, ScenarioBundle]:
        """Load all scenarios from subdirectories."""
        scenarios = {}
        
        for scenario_dir in self.scenarios_root.iterdir():
            if not scenario_dir.is_dir():
                continue
            
            try:
                bundle = ScenarioBundle.load_from_directory(scenario_dir)
                scenarios[bundle.metadata.slug] = bundle
                logger.info(f"Loaded scenario: {bundle.metadata.slug}")
            except Exception as e:
                logger.error(f"Failed to load scenario from {scenario_dir}: {e}")
        
        return scenarios
