from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ResolutionCreate(BaseModel):
    root_cause: str = Field(min_length=5)
    debugging_steps: Optional[str] = None
    solution_description: str = Field(min_length=5)
    is_verified: bool = False

    @field_validator("root_cause", "solution_description")
    @classmethod
    def clean_required_text(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 5:
            raise ValueError("Text must contain at least 5 characters.")
        return value


class ResolutionUpdate(BaseModel):
    root_cause: Optional[str] = Field(default=None, min_length=5)
    debugging_steps: Optional[str] = None
    solution_description: Optional[str] = Field(default=None, min_length=5)
    is_verified: Optional[bool] = None


class ResolutionResponse(BaseModel):
    resolution_id: UUID
    issue_id: UUID
    resolved_by: UUID
    root_cause: str
    debugging_steps: Optional[str] = None
    solution_description: str
    is_verified: bool
    resolved_at: datetime

    model_config = ConfigDict(from_attributes=True)
