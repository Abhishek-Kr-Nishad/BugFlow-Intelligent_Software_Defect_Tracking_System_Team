
from typing import Any

from pydantic import BaseModel


class AnalyticsResponse(BaseModel):
    total_issues: int
    status_counts: dict[str, int]
    severity_counts: dict[str, int]
    priority_counts: dict[str, int]
    resolution_rate: float
    average_resolution_hours: float | None
    daily_trends: list[dict[str, Any]]
    sprint_breakdown: list[dict[str, Any]]
    release_breakdown: list[dict[str, Any]]
