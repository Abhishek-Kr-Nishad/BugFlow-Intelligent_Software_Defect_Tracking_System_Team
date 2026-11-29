
import uuid

from sqlalchemy import (
    Column,
    String,
    DateTime,
    Text,
    ForeignKey,
    Boolean,
    Date,
    Numeric
)

from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from database import Base


# =====================================
# 1. USER MODEL
# =====================================

class User(Base):
    __tablename__ = "users"

    user_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    role = Column(String, nullable=False)
    created_at = Column(DateTime, server_default=func.now())


# =====================================
# 2. PROJECT MODEL
# =====================================

class Project(Base):
    __tablename__ = "projects"

    project_id = Column(UUID(as_uuid=True), primary_key=True,
                        server_default=func.gen_random_uuid())
    project_name = Column(String(150), nullable=False)
    description = Column(Text, nullable=True)
    created_by = Column(UUID(as_uuid=True),
                        ForeignKey("users.user_id"), nullable=False)
    created_at = Column(DateTime, server_default=func.now())


# =====================================
# 3. PROJECT MEMBER MODEL
# =====================================

class ProjectMember(Base):
    __tablename__ = "project_members"

    project_id = Column(UUID(as_uuid=True),
                        ForeignKey("projects.project_id", ondelete="CASCADE"),
                        primary_key=True)
    user_id = Column(UUID(as_uuid=True),
                     ForeignKey("users.user_id", ondelete="CASCADE"),
                     primary_key=True)
    role = Column(String, nullable=False)
    joined_at = Column(DateTime, server_default=func.now())


# =====================================
# 4. ISSUE MODEL
# =====================================

class Issue(Base):
    __tablename__ = "issues"

    issue_id = Column(UUID(as_uuid=True), primary_key=True,
                      server_default=func.gen_random_uuid())

    project_id = Column(UUID(as_uuid=True),
                        ForeignKey("projects.project_id"), nullable=False)

    sprint_id = Column(UUID(as_uuid=True),
                       ForeignKey("sprints.sprint_id", ondelete="SET NULL"),
                       nullable=True)

    release_id = Column(UUID(as_uuid=True),
                        ForeignKey("releases.release_id", ondelete="SET NULL"),
                        nullable=True)

    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    issue_type = Column(String, nullable=True)
    severity = Column(String, nullable=True)
    priority = Column(String, nullable=True)
    status = Column(String, nullable=True)

    created_by = Column(UUID(as_uuid=True),
                        ForeignKey("users.user_id"), nullable=False)

    assigned_to = Column(UUID(as_uuid=True),
                         ForeignKey("users.user_id"), nullable=True)

    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(),
                         onupdate=func.now())


# =====================================
# 5. COMMENT MODEL
# =====================================

class Comment(Base):
    __tablename__ = "comments"

    comment_id = Column(UUID(as_uuid=True), primary_key=True,
                        server_default=func.gen_random_uuid())

    issue_id = Column(UUID(as_uuid=True),
                      ForeignKey("issues.issue_id", ondelete="CASCADE"),
                      nullable=False)

    user_id = Column(UUID(as_uuid=True),
                     ForeignKey("users.user_id", ondelete="CASCADE"),
                     nullable=False)

    comment_text = Column(Text, nullable=False)
    created_at = Column(DateTime, server_default=func.now())


# =====================================
# 6. ISSUE HISTORY MODEL
# =====================================

class IssueHistory(Base):
    __tablename__ = "issue_history"

    history_id = Column(UUID(as_uuid=True), primary_key=True,
                        server_default=func.gen_random_uuid())

    issue_id = Column(UUID(as_uuid=True),
                      ForeignKey("issues.issue_id", ondelete="CASCADE"),
                      nullable=False)

    changed_by = Column(UUID(as_uuid=True),
                        ForeignKey("users.user_id"), nullable=False)

    field_changed = Column(String, nullable=False)
    old_value = Column(Text, nullable=True)
    new_value = Column(Text, nullable=True)
    changed_at = Column(DateTime, server_default=func.now())


# =====================================
# 7. ISSUE RESOLUTION MODEL
# =====================================

class IssueResolution(Base):
    __tablename__ = "issue_resolution"

    resolution_id = Column(UUID(as_uuid=True), primary_key=True,
                           server_default=func.gen_random_uuid())

    issue_id = Column(UUID(as_uuid=True),
                      ForeignKey("issues.issue_id", ondelete="CASCADE"),
                      nullable=False, unique=True)

    resolved_by = Column(UUID(as_uuid=True),
                         ForeignKey("users.user_id"), nullable=False)

    root_cause = Column(Text, nullable=False)
    debugging_steps = Column(Text, nullable=True)
    solution_description = Column(Text, nullable=False)
    is_verified = Column(Boolean, default=False)
    resolved_at = Column(DateTime, server_default=func.now())


# =====================================
# 8. ISSUE ATTACHMENT MODEL
# =====================================

class IssueAttachment(Base):
    __tablename__ = "issue_attachments"

    attachment_id = Column(UUID(as_uuid=True), primary_key=True,
                           server_default=func.gen_random_uuid())

    issue_id = Column(UUID(as_uuid=True),
                      ForeignKey("issues.issue_id", ondelete="CASCADE"),
                      nullable=False)

    uploaded_by = Column(UUID(as_uuid=True),
                         ForeignKey("users.user_id"), nullable=False)

    file_name = Column(String(255), nullable=False)
    file_path = Column(Text, nullable=False)
    file_type = Column(String(100), nullable=True)
    uploaded_at = Column(DateTime, server_default=func.now())


# =====================================
# 9. NOTIFICATION MODEL
# =====================================

class Notification(Base):
    __tablename__ = "notifications"

    notification_id = Column(UUID(as_uuid=True), primary_key=True,
                             server_default=func.gen_random_uuid())

    user_id = Column(UUID(as_uuid=True),
                     ForeignKey("users.user_id", ondelete="CASCADE"),
                     nullable=False)

    issue_id = Column(UUID(as_uuid=True),
                      ForeignKey("issues.issue_id", ondelete="CASCADE"),
                      nullable=True)

    message = Column(Text, nullable=False)
    notification_type = Column(String(50), nullable=False)
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now())


# =====================================
# 10. AI RECOMMENDATION MODEL
# =====================================

class AIRecommendation(Base):
    __tablename__ = "ai_recommendations"

    recommendation_id = Column(UUID(as_uuid=True), primary_key=True,
                               server_default=func.gen_random_uuid())

    issue_id = Column(UUID(as_uuid=True),
                      ForeignKey("issues.issue_id", ondelete="CASCADE"),
                      nullable=False)

    predicted_severity = Column(String(20), nullable=True)
    suggested_priority = Column(String(20), nullable=True)
    possible_root_cause = Column(Text, nullable=True)
    suggested_solution = Column(Text, nullable=True)
    confidence_score = Column(Numeric(5, 2), nullable=True)
    created_at = Column(DateTime, server_default=func.now())


# =====================================
# 11. SPRINT MODEL
# =====================================

class Sprint(Base):
    __tablename__ = "sprints"

    sprint_id = Column(UUID(as_uuid=True), primary_key=True,
                       server_default=func.gen_random_uuid())

    project_id = Column(UUID(as_uuid=True),
                        ForeignKey("projects.project_id", ondelete="CASCADE"),
                        nullable=False)

    sprint_name = Column(String(100), nullable=False)
    goal = Column(Text, nullable=True)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    status = Column(String(20), default="planned")
    created_at = Column(DateTime, server_default=func.now())


# =====================================
# 12. RELEASE MODEL
# =====================================

class Release(Base):
    __tablename__ = "releases"

    release_id = Column(UUID(as_uuid=True), primary_key=True,
                        server_default=func.gen_random_uuid())

    project_id = Column(UUID(as_uuid=True),
                        ForeignKey("projects.project_id", ondelete="CASCADE"),
                        nullable=False)

    version_number = Column(String(50), nullable=False)
    release_name = Column(String(100), nullable=True)
    description = Column(Text, nullable=True)
    release_date = Column(Date, nullable=True)
    status = Column(String(20), default="planned")
    created_at = Column(DateTime, server_default=func.now())
