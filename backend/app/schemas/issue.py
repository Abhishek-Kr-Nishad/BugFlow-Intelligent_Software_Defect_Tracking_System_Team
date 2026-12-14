
from datetime import datetime
from typing import Dict, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

IssueType = Literal["bug", "feature_request", "enhancement", "technical_debt"]
IssueSeverity = Literal["critical", "high", "medium", "low"]
IssuePriority = Literal["urgent", "high", "medium", "low"]
IssueStatus = Literal["open", "in_progress", "resolved", "closed"]


class IssueCreate(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    description: Optional[str] = None
    issue_type: IssueType = "bug"
    severity: IssueSeverity = "medium"
    priority: IssuePriority = "medium"
    status: IssueStatus = "open"
    assigned_to: Optional[UUID] = None
    sprint_id: Optional[UUID] = None
    release_id: Optional[UUID] = None

    @field_validator("title")
    @classmethod
    def clean_title(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 3:
            raise ValueError("Issue title must be at least 3 characters.")
        return cleaned


class IssueUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=3, max_length=255)
    description: Optional[str] = None
    issue_type: Optional[IssueType] = None
    severity: Optional[IssueSeverity] = None
    priority: Optional[IssuePriority] = None
    status: Optional[IssueStatus] = None
    assigned_to: Optional[UUID] = None
    sprint_id: Optional[UUID] = None
    release_id: Optional[UUID] = None


class IssueResponse(BaseModel):
    issue_id: UUID
    project_id: UUID
    title: str
    description: Optional[str] = None
    issue_type: Optional[str] = None
    severity: Optional[str] = None
    priority: Optional[str] = None
    status: Optional[str] = None
    created_by: UUID
    assigned_to: Optional[UUID] = None
    sprint_id: Optional[UUID] = None
    release_id: Optional[UUID] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CommentCreate(BaseModel):
    comment_text: str = Field(min_length=1, max_length=5000)

    @field_validator("comment_text")
    @classmethod
    def clean_comment(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Comment cannot be empty.")
        return cleaned


class CommentResponse(BaseModel):
    comment_id: UUID
    issue_id: UUID
    user_id: UUID
    author_name: Optional[str] = None
    comment_text: str
    created_at: datetime


class IssueHistoryResponse(BaseModel):
    history_id: UUID
    issue_id: UUID
    changed_by: UUID
    field_changed: str
    old_value: Optional[str] = None
    new_value: Optional[str] = None
    changed_at: datetime

    model_config = ConfigDict(from_attributes=True)


class IssueSummaryResponse(BaseModel):
    project_id: UUID
    total_issues: int
    open_issues: int
    in_progress_issues: int
    resolved_issues: int
    closed_issues: int
    by_severity: Dict[str, int]
    by_priority: Dict[str, int]
