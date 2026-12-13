from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class AIRecommendationResponse(BaseModel):
    """Serialized AI triage recommendation returned by the API."""

    recommendation_id: UUID
    issue_id: UUID
    predicted_severity: Optional[str] = None
    suggested_priority: Optional[str] = None
    possible_root_cause: Optional[str] = None
    suggested_solution: Optional[str] = None
    confidence_score: Optional[float] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
