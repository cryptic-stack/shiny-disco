"""Pydantic schemas for API request/response models."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


# === User Schemas ===
class UserBase(BaseModel):
    """Base user schema."""

    email: str
    display_name: str


class UserCreate(UserBase):
    """User creation schema."""

    oidc_sub: str


class UserResponse(UserBase):
    """User response schema."""

    id: int
    oidc_sub: str
    is_active: bool
    last_login_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True


class UserDetailResponse(UserResponse):
    """Detailed user response with roles."""

    roles: list[str] = []


# === Role Schemas ===
class RoleResponse(BaseModel):
    """Role response schema."""

    id: int
    name: str

    class Config:
        from_attributes = True


# === Scenario Schemas ===
class ScenarioBase(BaseModel):
    """Base scenario schema."""

    slug: str
    title: str
    description: Optional[str] = None
    difficulty: str
    estimated_minutes: int
    enabled: bool = True


class ScenarioResponse(ScenarioBase):
    """Scenario response schema."""

    id: int
    launch_type: str
    created_at: datetime

    class Config:
        from_attributes = True


class ScenarioDetailResponse(ScenarioResponse):
    """Detailed scenario response."""

    hints_count: int = 0
    flags_count: int = 0


# === Lab Schemas ===
class LabBase(BaseModel):
    """Base lab schema."""

    scenario_id: int


class LabLaunchRequest(BaseModel):
    """Lab launch request."""

    scenario_id: int
    team_id: Optional[int] = None


class LabResponse(BaseModel):
    """Lab response schema."""

    id: int
    scenario_id: int
    status: str
    owner_user_id: int
    netbird_group_name: Optional[str] = None
    started_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True


class LabDetailResponse(LabResponse):
    """Detailed lab response."""

    scenario_title: str
    provisioner_type: str
    worker_node: Optional[str] = None
    range_network_cidr: Optional[str] = None
    resources: list[dict] = []
    netbird_access_status: Optional[str] = None


# === Flag & Hint Schemas ===
class HintResponse(BaseModel):
    """Hint response schema."""

    id: int
    title: str
    content: str
    sort_order: int

    class Config:
        from_attributes = True


class FlagSubmissionRequest(BaseModel):
    """Flag submission request."""

    flag_value: str = Field(..., min_length=1, max_length=500)


class FlagResponse(BaseModel):
    """Flag response schema (without value)."""

    id: int
    key: str
    points: int

    class Config:
        from_attributes = True


class FlagSubmissionResponse(BaseModel):
    """Flag submission response."""

    is_correct: bool
    message: str
    points_earned: Optional[int] = None


# === Audit Event Schemas ===
class AuditEventResponse(BaseModel):
    """Audit event response schema."""

    id: int
    actor_user_id: Optional[int] = None
    event_type: str
    target_type: Optional[str] = None
    target_id: Optional[int] = None
    metadata_json: Optional[dict] = None
    created_at: datetime

    class Config:
        from_attributes = True


# === Auth Schemas ===
class LoginResponse(BaseModel):
    """Login response."""

    redirect_url: str


class LogoutResponse(BaseModel):
    """Logout response."""

    message: str = "Successfully logged out"


class CurrentUserResponse(BaseModel):
    """Current user response."""

    id: int
    email: str
    display_name: str
    roles: list[str]
    is_active: bool

    class Config:
        from_attributes = True


# === Health Check ===
class HealthResponse(BaseModel):
    """Health check response."""

    status: str = "healthy"
    version: str = "0.1.0"
    environment: str
