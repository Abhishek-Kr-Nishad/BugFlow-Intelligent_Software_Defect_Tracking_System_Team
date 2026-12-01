
"""add sprint release resolution tables

Revision ID: a925e4a4f059
Revises: 0001_initial_core
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a925e4a4f059"
down_revision: Union[str, Sequence[str], None] = "0001_initial_core"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create sprints
    op.create_table(
        "sprints",
        sa.Column("sprint_id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("sprint_name", sa.String(length=100), nullable=False),
        sa.Column("goal", sa.Text(), nullable=True),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["projects.project_id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("sprint_id"),
    )

    # 2. Create releases
    op.create_table(
        "releases",
        sa.Column("release_id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("version_number", sa.String(length=50), nullable=False),
        sa.Column("release_name", sa.String(length=100), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("release_date", sa.Date(), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["projects.project_id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("release_id"),
        sa.UniqueConstraint(
            "project_id",
            "version_number",
            name="unique_project_version",
        ),
    )

    # 3. Add Sprint and Release references to issues
    op.add_column(
        "issues",
        sa.Column("sprint_id", sa.Uuid(), nullable=True),
    )
    op.add_column(
        "issues",
        sa.Column("release_id", sa.Uuid(), nullable=True),
    )
    op.create_foreign_key(
        "fk_issues_sprint_id_sprints",
        "issues",
        "sprints",
        ["sprint_id"],
        ["sprint_id"],
        ondelete="SET NULL",
    )
    op.create_foreign_key(
        "fk_issues_release_id_releases",
        "issues",
        "releases",
        ["release_id"],
        ["release_id"],
        ondelete="SET NULL",
    )

    # 4. Create issue resolutions
    op.create_table(
        "issue_resolution",
        sa.Column("resolution_id", sa.Uuid(), nullable=False),
        sa.Column("issue_id", sa.Uuid(), nullable=False),
        sa.Column("resolved_by", sa.Uuid(), nullable=False),
        sa.Column("root_cause", sa.Text(), nullable=False),
        sa.Column("debugging_steps", sa.Text(), nullable=True),
        sa.Column("solution_description", sa.Text(), nullable=False),
        sa.Column("is_verified", sa.Boolean(), nullable=False),
        sa.Column(
            "resolved_at",
            sa.DateTime(),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["issue_id"],
            ["issues.issue_id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["resolved_by"],
            ["users.user_id"],
        ),
        sa.PrimaryKeyConstraint("resolution_id"),
        sa.UniqueConstraint("issue_id"),
    )

    # 5. Create issue attachments
    op.create_table(
        "issue_attachments",
        sa.Column("attachment_id", sa.Uuid(), nullable=False),
        sa.Column("issue_id", sa.Uuid(), nullable=False),
        sa.Column("uploaded_by", sa.Uuid(), nullable=False),
        sa.Column("file_name", sa.String(length=255), nullable=False),
        sa.Column("file_path", sa.Text(), nullable=False),
        sa.Column("file_type", sa.String(length=100), nullable=True),
        sa.Column(
            "uploaded_at",
            sa.DateTime(),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["issue_id"],
            ["issues.issue_id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["uploaded_by"],
            ["users.user_id"],
        ),
        sa.PrimaryKeyConstraint("attachment_id"),
    )

    # 6. Create notifications
    op.create_table(
        "notifications",
        sa.Column("notification_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("issue_id", sa.Uuid(), nullable=True),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("notification_type", sa.String(length=50), nullable=False),
        sa.Column("is_read", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["issue_id"],
            ["issues.issue_id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.user_id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("notification_id"),
    )

    # 7. Create AI recommendations
    op.create_table(
        "ai_recommendations",
        sa.Column("recommendation_id", sa.Uuid(), nullable=False),
        sa.Column("issue_id", sa.Uuid(), nullable=False),
        sa.Column("predicted_severity", sa.String(length=20), nullable=True),
        sa.Column("suggested_priority", sa.String(length=20), nullable=True),
        sa.Column("possible_root_cause", sa.Text(), nullable=True),
        sa.Column("suggested_solution", sa.Text(), nullable=True),
        sa.Column("confidence_score", sa.Numeric(5, 2), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["issue_id"],
            ["issues.issue_id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("recommendation_id"),
    )


def downgrade() -> None:
    op.drop_table("ai_recommendations")
    op.drop_table("notifications")
    op.drop_table("issue_attachments")
    op.drop_table("issue_resolution")

    op.drop_constraint(
        "fk_issues_release_id_releases",
        "issues",
        type_="foreignkey",
    )
    op.drop_constraint(
        "fk_issues_sprint_id_sprints",
        "issues",
        type_="foreignkey",
    )
    op.drop_column("issues", "release_id")
    op.drop_column("issues", "sprint_id")

    op.drop_table("releases")
    op.drop_table("sprints")
