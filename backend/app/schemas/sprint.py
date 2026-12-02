from datetime import date, datetime
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

SprintStatus = Literal["planned", "active", "completed", "cancelled"]


class SprintCreate(BaseModel):
    sprint_name: str = Field(min_length=2, max_length=100)
    goal: Optional[str] = None
    start_date: date
    end_date: date
    status: SprintStatus = "planned"

    @field_validator("sprint_name")
    @classmethod
    def clean_sprint_name(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise ValueError("Sprint name must contain at least 2 characters.")
        return value

    @field_validator("end_date")
    @classmethod
    def validate_dates(cls, value: date, info):
        start_date = info.data.get("start_date")
        if start_date and value < start_date:
            raise ValueError("Sprint end date cannot be before its start date.")
        return value


class SprintUpdate(BaseModel):
    sprint_name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    goal: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    status: Optional[SprintStatus] = None


class SprintResponse(BaseModel):
    sprint_id: UUID
    project_id: UUID
    sprint_name: str
    goal: Optional[str] = None
    start_date: date
    end_date: date
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
