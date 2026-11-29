
from pydantic import BaseModel, EmailStr, Field
from uuid import UUID
class UserCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8)
    role: str = "developer"


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)


class ProjectCreate(BaseModel):
    project_name: str = Field(min_length=3, max_length=150)
    description: str | None = None

from uuid import UUID

class ProjectMemberCreate(BaseModel):
    user_id: UUID
    role: str = Field(pattern="^(project_manager|developer)$")
class IssueCreate(BaseModel):
    project_id: UUID
    title: str = Field(min_length=3, max_length=200)
    description: str | None = None
    issue_type: str = "bug"
    severity: str = "medium"
    priority: str = "medium"
    status: str = "open"
    assigned_to: UUID | None = None


class IssueUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=200)
    description: str | None = None
    issue_type: str | None = None
    severity: str | None = None
    priority: str | None = None
    status: str | None = None
    assigned_to: UUID | None = None

    # -----------------------------
# COMMENT SCHEMA
# -----------------------------

class CommentCreate(BaseModel):
    issue_id: UUID
    comment_text: str


from pydantic import BaseModel
from typing import Optional


class IssueResolutionCreate(BaseModel):
    root_cause: str
    debugging_steps: Optional[str] = None
    solution_description: str   