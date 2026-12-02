from datetime import datetime
import uuid

from sqlalchemy import DateTime, ForeignKey, Numeric, String, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..db.base import Base


class AIRecommendation(Base):
    """AI-generated recommendations for an issue."""

    __tablename__ = "ai_recommendations"

    recommendation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    issue_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("issues.issue_id", ondelete="CASCADE"),
        nullable=False,
    )
    predicted_severity: Mapped[str | None] = mapped_column(
        String(20), nullable=True
    )
    suggested_priority: Mapped[str | None] = mapped_column(
        String(20), nullable=True
    )
    possible_root_cause: Mapped[str | None] = mapped_column(Text, nullable=True)
    suggested_solution: Mapped[str | None] = mapped_column(Text, nullable=True)
    confidence_score: Mapped[float | None] = mapped_column(
        Numeric(5, 2), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )

    issue = relationship("Issue")