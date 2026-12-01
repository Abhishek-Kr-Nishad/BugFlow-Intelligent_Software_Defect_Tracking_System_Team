from datetime import datetime
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

ProjectRole = Literal["project_manager", "developer", "tester"]


class ProjectCreate(BaseModel):
    project_name: str = Field(min_length=3, max_length=150)
    description: Optional[str] = None

    @field_validator("project_name")
    @classmethod
    def clean_project_name(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 3:
            raise ValueError("Project name must be at least 3 characters.")
        return cleaned


class ProjectUpdate(BaseModel):
    project_name: Optional[str] = Field(default=None, min_length=3, max_length=150)
    description: Optional[str] = None


class ProjectResponse(BaseModel):
    project_id: UUID
    project_name: str
    description: Optional[str] = None
    created_by: UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ProjectMemberCreate(BaseModel):
    user_id: UUID
    role: ProjectRole = "developer"


class ProjectMemberResponse(BaseModel):
    project_id: UUID
    user_id: UUID
    name: str
    email: str
    role: str
    joined_at: datetime
