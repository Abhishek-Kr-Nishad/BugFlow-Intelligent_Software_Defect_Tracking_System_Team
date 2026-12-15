from datetime import date, datetime
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


ReleaseStatus = Literal[
    "planned",
    "in_progress",
    "released",
    "archived",
]


class ReleaseCreate(BaseModel):
    version_number: str = Field(min_length=1, max_length=50)
    release_name: Optional[str] = Field(default=None, max_length=100)
    description: Optional[str] = None
    release_date: Optional[date] = None
    status: ReleaseStatus = "planned"

    @field_validator("version_number")
    @classmethod
    def clean_version_number(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Version number cannot be empty.")
        return value


class ReleaseUpdate(BaseModel):
    version_number: Optional[str] = Field(
        default=None, min_length=1, max_length=50
    )
    release_name: Optional[str] = Field(default=None, max_length=100)
    description: Optional[str] = None
    release_date: Optional[date] = None
    status: Optional[ReleaseStatus] = None

    @field_validator("version_number")
    @classmethod
    def clean_version_number(cls, value):
        if value is None:
            return value
        value = value.strip()
        if not value:
            raise ValueError("Version number cannot be empty.")
        return value


class ReleaseResponse(BaseModel):
    release_id: UUID
    project_id: UUID
    version_number: str
    release_name: Optional[str] = None
    description: Optional[str] = None
    release_date: Optional[date] = None
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)