
from pydantic import BaseModel, EmailStr, Field
from uuid import UUID
from datetime import datetime, date
from decimal import Decimal
from typing import Optional


# -----------------------------
# USER SCHEMAS
# -----------------------------

class UserCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8)
    role: str = "developer"


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)


# -----------------------------
# PROJECT SCHEMAS
# -----------------------------

class ProjectCreate(BaseModel):
    project_name: str = Field(min_length=3, max_length=150)
    description: Optional[str] = None


# -----------------------------
# PROJECT MEMBER SCHEMAS
# -----------------------------

class ProjectMemberCreate(BaseModel):
    user_id: UUID
    role: str = Field(pattern="^(project_manager|developer)$")


# -----------------------------
# ISSUE SCHEMAS
# -----------------------------

class IssueCreate(BaseModel):
    project_id: UUID
    title: str = Field(min_length=3, max_length=200)
    description: Optional[str] = None
    issue_type: str = "bug"
    severity: str = "medium"
    priority: str = "medium"
    status: str = "open"
    assigned_to: Optional[UUID] = None


class IssueUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=3, max_length=200)
    description: Optional[str] = None
    issue_type: Optional[str] = None
    severity: Optional[str] = None
    priority: Optional[str] = None
    status: Optional[str] = None
    assigned_to: Optional[UUID] = None


# -----------------------------
# COMMENT SCHEMAS
# -----------------------------

class CommentCreate(BaseModel):
    issue_id: UUID
    comment_text: str


# -----------------------------
# ISSUE HISTORY SCHEMAS
# -----------------------------

class IssueHistoryResponse(BaseModel):
    history_id: UUID
    issue_id: UUID
    changed_by: UUID
    field_changed: str
    old_value: Optional[str] = None
    new_value: Optional[str] = None
    changed_at: datetime

    class Config:
        from_attributes = True


# -----------------------------
# ISSUE RESOLUTION SCHEMAS
# -----------------------------

class IssueResolutionCreate(BaseModel):
    root_cause: str
    debugging_steps: Optional[str] = None
    solution_description: str


class IssueResolutionResponse(BaseModel):
    resolution_id: UUID
    issue_id: UUID
    resolved_by: UUID
    root_cause: str
    debugging_steps: Optional[str] = None
    solution_description: str
    is_verified: bool
    resolved_at: datetime

    class Config:
        from_attributes = True


# -----------------------------
# ISSUE ATTACHMENT SCHEMAS
# -----------------------------

class IssueAttachmentCreate(BaseModel):
    issue_id: UUID
    file_name: str
    file_path: str
    file_type: Optional[str] = None


class IssueAttachmentResponse(BaseModel):
    attachment_id: UUID
    issue_id: UUID
    uploaded_by: UUID
    file_name: str
    file_path: str
    file_type: Optional[str] = None
    uploaded_at: datetime

    class Config:
        from_attributes = True


# -----------------------------
# NOTIFICATION SCHEMAS
# -----------------------------

class NotificationCreate(BaseModel):
    user_id: UUID
    issue_id: Optional[UUID] = None
    message: str
    notification_type: str


class NotificationResponse(BaseModel):
    notification_id: UUID
    user_id: UUID
    issue_id: Optional[UUID] = None
    message: str
    notification_type: str
    is_read: bool
    created_at: datetime

    class Config:
        from_attributes = True


# -----------------------------
# AI RECOMMENDATION SCHEMAS
# -----------------------------

class AIRecommendationCreate(BaseModel):
    issue_id: UUID
    predicted_severity: Optional[str] = None
    suggested_priority: Optional[str] = None
    possible_root_cause: Optional[str] = None
    suggested_solution: Optional[str] = None
    confidence_score: Optional[Decimal] = None


class AIRecommendationResponse(BaseModel):
    recommendation_id: UUID
    issue_id: UUID
    predicted_severity: Optional[str] = None
    suggested_priority: Optional[str] = None
    possible_root_cause: Optional[str] = None
    suggested_solution: Optional[str] = None
    confidence_score: Optional[Decimal] = None
    created_at: datetime

    class Config:
        from_attributes = True


# -----------------------------
# SPRINT SCHEMAS
# -----------------------------

class SprintCreate(BaseModel):
    project_id: UUID
    sprint_name: str
    goal: Optional[str] = None
    start_date: date
    end_date: date
    status: str = "planned"


class SprintResponse(BaseModel):
    sprint_id: UUID
    project_id: UUID
    sprint_name: str
    goal: Optional[str] = None
    start_date: date
    end_date: date
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


# -----------------------------
# RELEASE SCHEMAS
# -----------------------------

class ReleaseCreate(BaseModel):
    project_id: UUID
    version_number: str
    release_name: Optional[str] = None
    description: Optional[str] = None
    release_date: Optional[date] = None
    status: str = "planned"


class ReleaseResponse(BaseModel):
    release_id: UUID
    project_id: UUID
    version_number: str
    release_name: Optional[str] = None
    description: Optional[str] = None
    release_date: Optional[date] = None
    status: str
    created_at: datetime

    class Config:
        from_attributes = True
