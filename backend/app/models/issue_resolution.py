from datetime import datetime
import uuid

from sqlalchemy import Boolean, DateTime, ForeignKey, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..db.base import Base


class IssueResolution(Base):
    """Stores the root cause and solution for a resolved issue."""

    __tablename__ = "issue_resolution"

    resolution_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    issue_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("issues.issue_id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    resolved_by: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.user_id"), nullable=False
    )
    root_cause: Mapped[str] = mapped_column(Text, nullable=False)
    debugging_steps: Mapped[str | None] = mapped_column(Text, nullable=True)
    solution_description: Mapped[str] = mapped_column(Text, nullable=False)
    is_verified: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    resolved_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )

    issue = relationship("Issue", back_populates="resolution")
    resolver = relationship("User")