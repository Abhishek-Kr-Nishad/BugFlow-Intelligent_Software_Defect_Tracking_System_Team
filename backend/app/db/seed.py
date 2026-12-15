
from datetime import date, timedelta

from sqlalchemy.orm import Session

from .session import SessionLocal, engine
from ..core.security import hash_password
from ..models import (
    User,
    Project,
    ProjectMember,
    Sprint,
    Release,
    Issue,
    Comment,
)


DEMO_PASSWORD = "BugFlow@123"
PROJECT_NAME = "BugFlow Demo Project"


def get_or_create_user(
    db: Session,
    name: str,
    email: str,
    role: str,
) -> User:
    user = db.query(User).filter(User.email == email).first()

    if user is None:
        user = User(
            name=name,
            email=email,
            password_hash=hash_password(DEMO_PASSWORD),
            role=role,
        )
        db.add(user)
        db.flush()

    return user


def get_or_create_membership(
    db: Session,
    project_id,
    user_id,
    role: str,
) -> None:
    membership = (
        db.query(ProjectMember)
        .filter(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == user_id,
        )
        .first()
    )

    if membership is None:
        db.add(
            ProjectMember(
                project_id=project_id,
                user_id=user_id,
                role=role,
            )
        )


def seed_database() -> None:
    if engine is None or SessionLocal is None:
        raise RuntimeError(
            "Database is not configured. Check backend/.env."
        )

    db = SessionLocal()

    try:
        # 1. Create demo users
        admin = get_or_create_user(
            db, "BugFlow Admin", "admin@bugflow.com", "admin"
        )
        pm = get_or_create_user(
            db, "BugFlow Manager", "pm@bugflow.com", "project_manager"
        )
        dev = get_or_create_user(
            db, "BugFlow Developer", "dev@bugflow.com", "developer"
        )
        user = get_or_create_user(
            db, "BugFlow User", "user@bugflow.com", "tester"
        )

        db.flush()

        # 2. Create demo project
        project = (
            db.query(Project)
            .filter(Project.project_name == PROJECT_NAME)
            .first()
        )

        if project is None:
            project = Project(
                project_name=PROJECT_NAME,
                description="Sample project for BugFlow demonstration.",
                created_by=pm.user_id,
            )
            db.add(project)
            db.flush()

        # 3. Add all four project members
        get_or_create_membership(
            db, project.project_id, admin.user_id, "project_manager"
        )
        get_or_create_membership(
            db, project.project_id, pm.user_id, "project_manager"
        )
        get_or_create_membership(
            db, project.project_id, dev.user_id, "developer"
        )
        get_or_create_membership(
            db, project.project_id, user.user_id, "tester"
        )

        db.flush()

        # 4. Create two sprints
        today = date.today()

        sprint_data = [
            {
                "sprint_name": "Sprint 1 - Foundation",
                "goal": "Complete initial issue tracking features.",
                "start_date": today - timedelta(days=14),
                "end_date": today - timedelta(days=1),
                "status": "completed",
            },
            {
                "sprint_name": "Sprint 2 - Workflow",
                "goal": "Complete sprint and release integration.",
                "start_date": today,
                "end_date": today + timedelta(days=13),
                "status": "active",
            },
        ]

        sprints = {}

        for data in sprint_data:
            sprint = (
                db.query(Sprint)
                .filter(
                    Sprint.project_id == project.project_id,
                    Sprint.sprint_name == data["sprint_name"],
                )
                .first()
            )

            if sprint is None:
                sprint = Sprint(
                    project_id=project.project_id,
                    **data,
                )
                db.add(sprint)
                db.flush()

            sprints[data["sprint_name"]] = sprint

        # 5. Create one release
        release = (
            db.query(Release)
            .filter(
                Release.project_id == project.project_id,
                Release.version_number == "1.0.0",
            )
            .first()
        )

        if release is None:
            release = Release(
                project_id=project.project_id,
                version_number="1.0.0",
                release_name="BugFlow Initial Release",
                description="Initial demonstration release.",
                release_date=today + timedelta(days=30),
                status="planned",
            )
            db.add(release)
            db.flush()

        # 6. Create sample issues linked to sprints and release
        issue_data = [
            {
                "title": "Login API validation error",
                "description": "Validate incorrect login credentials.",
                "issue_type": "bug",
                "severity": "high",
                "priority": "high",
                "status": "resolved",
                "sprint": "Sprint 1 - Foundation",
                "release": True,
                "assignee": dev,
            },
            {
                "title": "Implement project dashboard",
                "description": "Create the project overview dashboard.",
                "issue_type": "feature_request",
                "severity": "medium",
                "priority": "high",
                "status": "closed",
                "sprint": "Sprint 1 - Foundation",
                "release": True,
                "assignee": dev,
            },
            {
                "title": "Connect issues with releases",
                "description": "Add release association to issues.",
                "issue_type": "enhancement",
                "severity": "medium",
                "priority": "medium",
                "status": "in_progress",
                "sprint": "Sprint 2 - Workflow",
                "release": True,
                "assignee": dev,
            },
            {
                "title": "Improve issue search",
                "description": "Improve filtering and search functionality.",
                "issue_type": "technical_debt",
                "severity": "low",
                "priority": "low",
                "status": "open",
                "sprint": "Sprint 2 - Workflow",
                "release": False,
                "assignee": user,
            },
        ]

        for data in issue_data:
            issue = (
                db.query(Issue)
                .filter(
                    Issue.project_id == project.project_id,
                    Issue.title == data["title"],
                )
                .first()
            )

            if issue is None:
                issue = Issue(
                    project_id=project.project_id,
                    sprint_id=sprints[data["sprint"]].sprint_id,
                    release_id=(
                        release.release_id if data["release"] else None
                    ),
                    title=data["title"],
                    description=data["description"],
                    issue_type=data["issue_type"],
                    severity=data["severity"],
                    priority=data["priority"],
                    status=data["status"],
                    created_by=pm.user_id,
                    assigned_to=data["assignee"].user_id,
                )
                db.add(issue)
                db.flush()

            # 7. Add a sample comment if it does not already exist
            comment_text = "Demo comment for BugFlow project testing."

            existing_comment = (
                db.query(Comment)
                .filter(
                    Comment.issue_id == issue.issue_id,
                    Comment.user_id == pm.user_id,
                    Comment.comment_text == comment_text,
                )
                .first()
            )

            if existing_comment is None:
                db.add(
                    Comment(
                        issue_id=issue.issue_id,
                        user_id=pm.user_id,
                        comment_text=comment_text,
                    )
                )

        db.commit()

        print("BugFlow demo database seeded successfully!")
        print("Demo users: 4")
        print("Demo project: 1")
        print("Project members: 4")
        print("Sprints: 2")
        print("Release: 1")
        print("Sample issues: 4")
        print("Sample comments: up to 4")
        print("Demo password: BugFlow@123")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
