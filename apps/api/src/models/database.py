"""Database models for Cyber Range Portal."""

from datetime import datetime
from enum import Enum
from typing import Optional

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Enum as SQLEnum,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.db.database import Base


# === Enums ===
class LabStatus(str, Enum):
    """Lab provisioning status."""

    PENDING = "pending"
    PROVISIONING = "provisioning"
    ACTIVE = "active"
    PAUSED = "paused"
    RESETTING = "resetting"
    DESTROYING = "destroying"
    DESTROYED = "destroyed"
    FAILED = "failed"
    EXPIRED = "expired"


class LaunchType(str, Enum):
    """Lab launch type."""

    DOCKER = "docker"
    PROXMOX = "proxmox"
    HYBRID = "hybrid"


class ResourceType(str, Enum):
    """Lab resource type."""

    CONTAINER = "container"
    VIRTUAL_MACHINE = "virtual_machine"
    NETWORK = "network"
    SERVICE = "service"


class ProvisionerType(str, Enum):
    """Lab provisioner type."""

    DOCKER = "docker"
    PROXMOX = "proxmox"


class AuditEventType(str, Enum):
    """Audit event type."""

    USER_LOGIN = "user_login"
    USER_LOGOUT = "user_logout"
    SCENARIO_LAUNCHED = "scenario_launched"
    LAB_RESET = "lab_reset"
    LAB_DESTROYED = "lab_destroyed"
    HINT_INJECTED = "hint_injected"
    FLAG_SUBMITTED = "flag_submitted"
    ADMIN_SYNC = "admin_sync"
    SCENARIO_CREATED = "scenario_created"
    SCENARIO_UPDATED = "scenario_updated"


# === Models ===
class User(Base):
    """User model."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    oidc_sub: Mapped[str] = mapped_column(String(255), unique=True)
    email: Mapped[str] = mapped_column(String(255), unique=True)
    display_name: Mapped[str] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    user_roles: Mapped[list["UserRole"]] = relationship(back_populates="user")
    labs: Mapped[list["Lab"]] = relationship(back_populates="owner_user")
    flag_submissions: Mapped[list["FlagSubmission"]] = relationship(
        back_populates="user"
    )
    audit_events: Mapped[list["AuditEvent"]] = relationship(back_populates="actor_user")
    team_members: Mapped[list["TeamMember"]] = relationship(back_populates="user")


class Role(Base):
    """Role model."""

    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True)
    description: Mapped[Optional[str]] = mapped_column(Text)

    # Relationships
    user_roles: Mapped[list["UserRole"]] = relationship(back_populates="role")


class UserRole(Base):
    """User-Role association."""

    __tablename__ = "user_roles"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    role_id: Mapped[int] = mapped_column(ForeignKey("roles.id"))

    # Relationships
    user: Mapped[User] = relationship(back_populates="user_roles")
    role: Mapped[Role] = relationship(back_populates="user_roles")


class Team(Base):
    """Team model."""

    __tablename__ = "teams"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    slug: Mapped[str] = mapped_column(String(100), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    team_members: Mapped[list["TeamMember"]] = relationship(back_populates="team")
    labs: Mapped[list["Lab"]] = relationship(back_populates="team")


class TeamMember(Base):
    """Team-User association."""

    __tablename__ = "team_members"

    id: Mapped[int] = mapped_column(primary_key=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))

    # Relationships
    team: Mapped[Team] = relationship(back_populates="team_members")
    user: Mapped[User] = relationship(back_populates="team_members")


class Scenario(Base):
    """Scenario model."""

    __tablename__ = "scenarios"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True)
    title: Mapped[str] = mapped_column(String(255))
    description: Mapped[Optional[str]] = mapped_column(Text)
    difficulty: Mapped[str] = mapped_column(String(50))  # beginner, intermediate, advanced
    launch_type: Mapped[LaunchType] = mapped_column(
        SQLEnum(LaunchType), default=LaunchType.DOCKER
    )
    estimated_minutes: Mapped[int]
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    scenario_versions: Mapped[list["ScenarioVersion"]] = relationship(
        back_populates="scenario"
    )
    labs: Mapped[list["Lab"]] = relationship(back_populates="scenario")
    flags: Mapped[list["Flag"]] = relationship(back_populates="scenario")
    hints: Mapped[list["Hint"]] = relationship(back_populates="scenario")


class ScenarioVersion(Base):
    """Scenario version model."""

    __tablename__ = "scenario_versions"

    id: Mapped[int] = mapped_column(primary_key=True)
    scenario_id: Mapped[int] = mapped_column(ForeignKey("scenarios.id"))
    version: Mapped[int]
    runtime_type: Mapped[str] = mapped_column(String(50))  # docker, proxmox, etc.
    proxmox_template: Mapped[Optional[str]] = mapped_column(String(255))
    compose_bundle_path: Mapped[Optional[str]] = mapped_column(String(255))
    ansible_bundle_path: Mapped[Optional[str]] = mapped_column(String(255))
    netbird_policy_template: Mapped[Optional[str]] = mapped_column(String(255))
    config_json: Mapped[Optional[dict]] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    scenario: Mapped[Scenario] = relationship(back_populates="scenario_versions")
    labs: Mapped[list["Lab"]] = relationship(back_populates="scenario_version")


class Lab(Base):
    """Lab instance model."""

    __tablename__ = "labs"

    id: Mapped[int] = mapped_column(primary_key=True)
    scenario_id: Mapped[int] = mapped_column(ForeignKey("scenarios.id"))
    scenario_version_id: Mapped[int] = mapped_column(ForeignKey("scenario_versions.id"))
    owner_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    team_id: Mapped[Optional[int]] = mapped_column(ForeignKey("teams.id"))
    status: Mapped[LabStatus] = mapped_column(
        SQLEnum(LabStatus), default=LabStatus.PENDING
    )
    provisioner_type: Mapped[ProvisionerType] = mapped_column(
        SQLEnum(ProvisionerType)
    )
    worker_node: Mapped[Optional[str]] = mapped_column(String(255))
    range_network_cidr: Mapped[Optional[str]] = mapped_column(String(50))
    netbird_group_name: Mapped[Optional[str]] = mapped_column(String(255))
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    stopped_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    scenario: Mapped[Scenario] = relationship(back_populates="labs")
    scenario_version: Mapped[ScenarioVersion] = relationship(back_populates="labs")
    owner_user: Mapped[User] = relationship(back_populates="labs")
    team: Mapped[Optional[Team]] = relationship(back_populates="labs")
    lab_resources: Mapped[list["LabResource"]] = relationship(back_populates="lab")
    flag_submissions: Mapped[list["FlagSubmission"]] = relationship(
        back_populates="lab"
    )


class LabResource(Base):
    """Lab resource tracking model."""

    __tablename__ = "lab_resources"

    id: Mapped[int] = mapped_column(primary_key=True)
    lab_id: Mapped[int] = mapped_column(ForeignKey("labs.id"))
    resource_type: Mapped[ResourceType] = mapped_column(SQLEnum(ResourceType))
    resource_ref: Mapped[str] = mapped_column(String(255))
    hostname: Mapped[Optional[str]] = mapped_column(String(255))
    ip_address: Mapped[Optional[str]] = mapped_column(String(50))
    metadata_json: Mapped[Optional[dict]] = mapped_column(JSON)

    # Relationships
    lab: Mapped[Lab] = relationship(back_populates="lab_resources")


class Flag(Base):
    """Flag model."""

    __tablename__ = "flags"

    id: Mapped[int] = mapped_column(primary_key=True)
    scenario_id: Mapped[int] = mapped_column(ForeignKey("scenarios.id"))
    key: Mapped[str] = mapped_column(String(255))
    value_hash: Mapped[str] = mapped_column(String(255))  # SHA256 hash
    points: Mapped[int] = mapped_column(Integer, default=10)

    # Relationships
    scenario: Mapped[Scenario] = relationship(back_populates="flags")
    flag_submissions: Mapped[list["FlagSubmission"]] = relationship(
        back_populates="flag"
    )


class FlagSubmission(Base):
    """Flag submission model."""

    __tablename__ = "flag_submissions"

    id: Mapped[int] = mapped_column(primary_key=True)
    flag_id: Mapped[int] = mapped_column(ForeignKey("flags.id"))
    lab_id: Mapped[int] = mapped_column(ForeignKey("labs.id"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    is_correct: Mapped[bool] = mapped_column(Boolean)
    submitted_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    flag: Mapped[Flag] = relationship(back_populates="flag_submissions")
    lab: Mapped[Lab] = relationship(back_populates="flag_submissions")
    user: Mapped[User] = relationship(back_populates="flag_submissions")


class Hint(Base):
    """Hint model."""

    __tablename__ = "hints"

    id: Mapped[int] = mapped_column(primary_key=True)
    scenario_id: Mapped[int] = mapped_column(ForeignKey("scenarios.id"))
    title: Mapped[str] = mapped_column(String(255))
    content: Mapped[str] = mapped_column(Text)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)

    # Relationships
    scenario: Mapped[Scenario] = relationship(back_populates="hints")


class AuditEvent(Base):
    """Audit event model."""

    __tablename__ = "audit_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    actor_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"))
    event_type: Mapped[AuditEventType] = mapped_column(SQLEnum(AuditEventType))
    target_type: Mapped[Optional[str]] = mapped_column(String(50))  # lab, scenario, user, etc.
    target_id: Mapped[Optional[int]]
    metadata_json: Mapped[Optional[dict]] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    actor_user: Mapped[Optional[User]] = relationship(back_populates="audit_events")
