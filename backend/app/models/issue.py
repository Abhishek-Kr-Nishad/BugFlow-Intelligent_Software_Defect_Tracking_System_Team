from datetime import datetime
import uuid

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..db.base import Base


class Issue(Base):
    """Software defect, feature request, enhancement, or technical debt item."""

    __tablename__ = "issues"
    __table_args__ = (
        CheckConstraint(
            "issue_type IN ('bug', 'feature_request', 'enhancement', 'technical_debt') OR issue_type IS NULL",
            name="ck_issues_issue_type",
        ),
        CheckConstraint(
            "severity IN ('critical', 'high', 'medium', 'low') OR severity IS NULL",
            name="ck_issues_severity",
        ),
        CheckConstraint(
            "priority IN ('urgent', 'high', 'medium', 'low') OR priority IS NULL",
            name="ck_issues_priority",
        ),
        CheckConstraint(
            "status IN ('open', 'in_progress', 'resolved', 'closed') OR status IS NULL",
            name="ck_issues_status",
        ),
    )

    issue_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),ForeignKey("projects.project_id", ondelete="CASCADE") , nullable=False, index=True
    )
    sprint_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("sprints.sprint_id", ondelete="SET NULL"),
        nullable=True,
    )
    release_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("releases.release_id", ondelete="SET NULL"),
        nullable=True,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    issue_type: Mapped[str | None] = mapped_column(String(30), nullable=True, default="bug")
    severity: Mapped[str | None] = mapped_column(String(20), nullable=True, default="medium")
    priority: Mapped[str | None] = mapped_column(String(20), nullable=True, default="medium")
    status: Mapped[str | None] = mapped_column(String(30), nullable=True, default="open")
    created_by: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.user_id"), nullable=False
    )
    assigned_to: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )

    project = relationship("Project", back_populates="issues")
    sprint = relationship("Sprint", back_populates="issues")
    release = relationship("Release", back_populates="issues")
    comments = relationship("Comment", back_populates="issue", cascade="all, delete-orphan")
    history = relationship("IssueHistory", back_populates="issue", cascade="all, delete-orphan")
    resolution = relationship(
        "IssueResolution",
        back_populates="issue",
        uselist=False,
        cascade="all, delete-orphan",
    )
    attachments = relationship(
        "IssueAttachment", back_populates="issue", cascade="all, delete-orphan"
    )

class Comment(Base):
    """Team discussion comment attached to an issue."""

    __tablename__ = "comments"

    comment_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    issue_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("issues.issue_id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False
    )
    comment_text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )

    issue = relationship("Issue", back_populates="comments")


class IssueHistory(Base):
    """Audit trail record capturing field-level changes on an issue."""

    __tablename__ = "issue_history"

    history_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    issue_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("issues.issue_id", ondelete="CASCADE"), nullable=False
    )
    changed_by: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.user_id"), nullable=False
    )
    field_changed: Mapped[str] = mapped_column(String(100), nullable=False)
    old_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    new_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    changed_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )

    issue = relationship("Issue", back_populates="history")
