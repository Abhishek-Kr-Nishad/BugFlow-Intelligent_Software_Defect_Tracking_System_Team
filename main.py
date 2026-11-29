from datetime import date
from typing import Optional
from pydantic import BaseModel
from pwdlib import PasswordHash
from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from sqlalchemy.orm import Session
from sqlalchemy import text

from uuid import UUID

from database import engine, SessionLocal
from models import (
    User,
    Project,
    ProjectMember,
    Issue,
    Comment,
    IssueHistory,
    IssueResolution,
    IssueAttachment,
    Notification,
    AIRecommendation,
    Sprint,
    Release
)

from schemas import (
    UserCreate,
    UserLogin,
    ProjectCreate,
    ProjectMemberCreate,
    IssueCreate,
    IssueUpdate,
    CommentCreate,
    IssueResolutionCreate
)

from auth import create_access_token, verify_access_token
from pwdlib import PasswordHash


app = FastAPI(title="BugFlow API")

oauth2_scheme = HTTPBearer()
password_hasher = PasswordHash.recommended()
class AttachmentCreate(BaseModel):
    file_name: str
    file_path: str
    file_type: Optional[str] = None


class RecommendationCreate(BaseModel):
    predicted_severity: Optional[str] = None
    suggested_priority: Optional[str] = None
    possible_root_cause: Optional[str] = None
    suggested_solution: Optional[str] = None
    confidence_score: Optional[float] = None


class SprintCreate(BaseModel):
    sprint_name: str
    goal: Optional[str] = None
    start_date: date
    end_date: date
    status: str = "planned"


class ReleaseCreate(BaseModel):
    version_number: str
    release_name: Optional[str] = None
    description: Optional[str] = None
    release_date: Optional[date] = None
    status: str = "planned"


class NotificationCreate(BaseModel):
    issue_id: Optional[UUID] = None
    message: str
    notification_type: str


class IssuePlanningUpdate(BaseModel):
    sprint_id: Optional[UUID] = None
    release_id: Optional[UUID] = None


# ---------------- DATABASE ----------------

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------------- AUTHENTICATION ----------------

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
):
    credentials_exception = HTTPException(
        status_code=401,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"}
    )

    payload = verify_access_token(credentials.credentials)

    if payload is None:
        raise credentials_exception

    user_id = payload.get("sub")

    if not user_id:
        raise credentials_exception

    try:
        user = db.query(User).filter(
            User.user_id == UUID(user_id)
        ).first()
    except ValueError:
        raise credentials_exception

    if user is None:
        raise credentials_exception

    return user


# ---------------- HOME ----------------

@app.get("/")
def home():
    return {"message": "Welcome to BugFlow API"}


@app.get("/test-db")
def test_database():
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))

    return {"message": "PostgreSQL connected successfully!"}


# ---------------- USER REGISTRATION ----------------

@app.post("/users/register", status_code=201)
def register_user(
    user_data: UserCreate,
    db: Session = Depends(get_db)
):
    existing_user = db.query(User).filter(
        User.email == user_data.email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    new_user = User(
        name=user_data.name,
        email=user_data.email,
        password_hash=password_hasher.hash(user_data.password),
        role=user_data.role
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return {
        "message": "User registered successfully",
        "user_id": str(new_user.user_id),
        "name": new_user.name,
        "email": new_user.email,
        "role": new_user.role
    }


# ---------------- USER LOGIN ----------------

@app.post("/users/login")
def login_user(
    user_data: UserLogin,
    db: Session = Depends(get_db)
):
    existing_user = db.query(User).filter(
        User.email == user_data.email
    ).first()

    if not existing_user:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    password_valid = password_hasher.verify(
        user_data.password,
        existing_user.password_hash
    )

    if not password_valid:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    access_token = create_access_token(
        data={"sub": str(existing_user.user_id)}
    )

    return {
        "message": "Login successful",
        "access_token": access_token,
        "token_type": "bearer",
        "user_id": str(existing_user.user_id),
        "name": existing_user.name,
        "email": existing_user.email,
        "role": existing_user.role
    }


# ---------------- PROJECT CREATION ----------------

@app.post("/projects/", status_code=201)
def create_project(
    project_data: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    new_project = Project(
        project_name=project_data.project_name,
        description=project_data.description,
        created_by=current_user.user_id
    )

    db.add(new_project)
    db.commit()
    db.refresh(new_project)

    return {
        "message": "Project created successfully",
        "project_id": str(new_project.project_id),
        "project_name": new_project.project_name,
        "description": new_project.description,
        "created_by": str(new_project.created_by)
    }


# ---------------- GET PROJECTS ----------------

@app.get("/projects/")
def get_projects(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    projects = db.query(Project).all()

    return [
        {
            "project_id": str(project.project_id),
            "project_name": project.project_name,
            "description": project.description,
            "created_by": str(project.created_by),
            "created_at": project.created_at
        }
        for project in projects
    ]


# ---------------- ADD PROJECT MEMBER ----------------

@app.post("/projects/{project_id}/members", status_code=201)
def add_project_member(
    project_id: UUID,
    member_data: ProjectMemberCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = db.query(Project).filter(
        Project.project_id == project_id
    ).first()

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    user = db.query(User).filter(
        User.user_id == member_data.user_id
    ).first()

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    existing_member = db.query(ProjectMember).filter(
        ProjectMember.project_id == project_id,
        ProjectMember.user_id == member_data.user_id
    ).first()

    if existing_member:
        raise HTTPException(
            status_code=409,
            detail="User is already a project member"
        )

    new_member = ProjectMember(
        project_id=project_id,
        user_id=member_data.user_id,
        role=member_data.role
    )

    db.add(new_member)
    db.commit()
    db.refresh(new_member)

    return {
        "message": "Project member added successfully",
        "project_id": str(project_id),
        "user_id": str(user.user_id),
        "name": user.name,
        "email": user.email,
        "role": new_member.role
    }


# ---------------- GET PROJECT MEMBERS ----------------

@app.get("/projects/{project_id}/members")
def get_project_members(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = db.query(Project).filter(
        Project.project_id == project_id
    ).first()

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    members = db.query(ProjectMember, User).join(
        User,
        ProjectMember.user_id == User.user_id
    ).filter(
        ProjectMember.project_id == project_id
    ).all()

    return [
        {
            "user_id": str(user.user_id),
            "name": user.name,
            "email": user.email,
            "role": member.role,
            "joined_at": member.joined_at
        }
        for member, user in members
    ]


# ---------------- CREATE ISSUE ----------------

@app.post("/projects/{project_id}/issues", status_code=201)
def create_issue(
    project_id: UUID,
    issue_data: IssueCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = db.query(Project).filter(
        Project.project_id == project_id
    ).first()

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    if issue_data.assigned_to is not None:
        member = db.query(ProjectMember).filter(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == issue_data.assigned_to
        ).first()

        if not member:
            raise HTTPException(
                status_code=400,
                detail="Assigned user is not a member of this project"
            )

    new_issue = Issue(
        project_id=project_id,
        title=issue_data.title,
        description=issue_data.description,
        issue_type=issue_data.issue_type,
        severity=issue_data.severity,
        priority=issue_data.priority,
        status=issue_data.status,
        created_by=current_user.user_id,
        assigned_to=issue_data.assigned_to
    )

    db.add(new_issue)
    db.commit()
    db.refresh(new_issue)

    return {
        "message": "Issue created successfully",
        "issue_id": str(new_issue.issue_id),
        "project_id": str(new_issue.project_id),
        "title": new_issue.title,
        "issue_type": new_issue.issue_type,
        "severity": new_issue.severity,
        "priority": new_issue.priority,
        "status": new_issue.status,
        "created_by": str(new_issue.created_by),
        "assigned_to": (
            str(new_issue.assigned_to)
            if new_issue.assigned_to else None
        )
    }


# ---------------- GET PROJECT ISSUES ----------------

@app.get("/projects/{project_id}/issues")
def get_project_issues(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = db.query(Project).filter(
        Project.project_id == project_id
    ).first()

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    issues = db.query(Issue).filter(
        Issue.project_id == project_id
    ).all()

    return [
        {
            "issue_id": str(issue.issue_id),
            "title": issue.title,
            "description": issue.description,
            "issue_type": issue.issue_type,
            "severity": issue.severity,
            "priority": issue.priority,
            "status": issue.status,
            "created_by": str(issue.created_by),
            "assigned_to": (
                str(issue.assigned_to)
                if issue.assigned_to else None
            ),
            "created_at": issue.created_at
        }
        for issue in issues
    ]


# ---------------- UPDATE ISSUE ----------------


@app.patch("/projects/{project_id}/issues/{issue_id}")
def update_issue(
    project_id: UUID,
    issue_id: UUID,
    issue_data: IssueUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    issue = db.query(Issue).filter(
        Issue.issue_id == issue_id,
        Issue.project_id == project_id
    ).first()

    if not issue:
        raise HTTPException(
            status_code=404,
            detail="Issue not found"
        )

    if issue_data.assigned_to is not None:
        member = db.query(ProjectMember).filter(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == issue_data.assigned_to
        ).first()

        if not member:
            raise HTTPException(
                status_code=400,
                detail="Assigned user is not a member of this project"
            )

    update_data = issue_data.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        old_value = getattr(issue, key)

        if old_value != value:
            record_issue_history(
                db=db,
                issue_id=issue.issue_id,
                user_id=current_user.user_id,
                field_changed=key,
                old_value=old_value,
                new_value=value
            )

            setattr(issue, key, value)

    db.commit()
    db.refresh(issue)

    return {
        "message": "Issue updated successfully",
        "issue_id": str(issue.issue_id),
        "title": issue.title,
        "status": issue.status,
        "priority": issue.priority,
        "assigned_to": (
            str(issue.assigned_to)
            if issue.assigned_to else None
        )
    }


# ---------------- FILTER ISSUES BY STATUS ----------------

@app.get("/projects/{project_id}/issues/filter")
def filter_issues_by_status(
    project_id: UUID,
    status: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = db.query(Project).filter(
        Project.project_id == project_id
    ).first()

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    issues = db.query(Issue).filter(
        Issue.project_id == project_id,
        Issue.status == status
    ).all()

    return [
        {
            "issue_id": str(issue.issue_id),
            "title": issue.title,
            "issue_type": issue.issue_type,
            "severity": issue.severity,
            "priority": issue.priority,
            "status": issue.status,
            "assigned_to": (
                str(issue.assigned_to)
                if issue.assigned_to else None
            )
        }
        for issue in issues
    ]


# ---------------- FILTER ISSUES BY PRIORITY ----------------

@app.get("/projects/{project_id}/issues/priority")
def filter_issues_by_priority(
    project_id: UUID,
    priority: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = db.query(Project).filter(
        Project.project_id == project_id
    ).first()

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    issues = db.query(Issue).filter(
        Issue.project_id == project_id,
        Issue.priority == priority
    ).all()

    return [
        {
            "issue_id": str(issue.issue_id),
            "title": issue.title,
            "priority": issue.priority,
            "status": issue.status,
            "assigned_to": (
                str(issue.assigned_to)
                if issue.assigned_to else None
            )
        }
        for issue in issues
    ]


# ---------------- FILTER ISSUES BY TYPE ----------------

@app.get("/projects/{project_id}/issues/type")
def filter_issues_by_type(
    project_id: UUID,
    issue_type: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = db.query(Project).filter(
        Project.project_id == project_id
    ).first()

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    issues = db.query(Issue).filter(
        Issue.project_id == project_id,
        Issue.issue_type == issue_type
    ).all()

    return [
        {
            "issue_id": str(issue.issue_id),
            "title": issue.title,
            "issue_type": issue.issue_type,
            "severity": issue.severity,
            "priority": issue.priority,
            "status": issue.status
        }
        for issue in issues
    ]


# ---------------- ISSUE SUMMARY ----------------

@app.get("/projects/{project_id}/issues/summary")
def get_issue_summary(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = db.query(Project).filter(
        Project.project_id == project_id
    ).first()

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    total = db.query(Issue).filter(
        Issue.project_id == project_id
    ).count()

    open_count = db.query(Issue).filter(
        Issue.project_id == project_id,
        Issue.status == "open"
    ).count()

    in_progress_count = db.query(Issue).filter(
        Issue.project_id == project_id,
        Issue.status == "in_progress"
    ).count()

    closed_count = db.query(Issue).filter(
        Issue.project_id == project_id,
        Issue.status == "closed"
    ).count()

    high_priority_count = db.query(Issue).filter(
        Issue.project_id == project_id,
        Issue.priority.in_(["high", "urgent"])
    ).count()

    return {
        "project_id": str(project_id),
        "total_issues": total,
        "open_issues": open_count,
        "in_progress_issues": in_progress_count,
        "closed_issues": closed_count,
        "high_and_urgent_priority_issues": high_priority_count
    }


# ---------------- SEVERITY SUMMARY ----------------

@app.get("/projects/{project_id}/issues/severity-summary")
def get_severity_summary(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = db.query(Project).filter(
        Project.project_id == project_id
    ).first()

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    severity_counts = {}

    for severity in ["critical", "high", "medium", "low"]:
        count = db.query(Issue).filter(
            Issue.project_id == project_id,
            Issue.severity == severity
        ).count()

        severity_counts[severity] = count

    return {
        "project_id": str(project_id),
        "severity_counts": severity_counts
    }



# -----------------------------
# CREATE ISSUE COMMENT
# -----------------------------

@app.post("/issues/{issue_id}/comments", status_code=201)
def create_comment(
    issue_id: UUID,
    comment_data: CommentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Check whether issue exists
    issue = db.query(Issue).filter(
        Issue.issue_id == issue_id
    ).first()

    if not issue:
        raise HTTPException(
            status_code=404,
            detail="Issue not found"
        )

    # Check whether user belongs to this project
    member = db.query(ProjectMember).filter(
        ProjectMember.project_id == issue.project_id,
        ProjectMember.user_id == current_user.user_id
    ).first()

    if not member:
        raise HTTPException(
            status_code=403,
            detail="You are not a member of this project"
        )

    # Check issue ID in request body
    if comment_data.issue_id != issue_id:
        raise HTTPException(
            status_code=400,
            detail="Issue ID mismatch"
        )

    # Create comment
    new_comment = Comment(
        issue_id=issue_id,
        user_id=current_user.user_id,
        comment_text=comment_data.comment_text
    )

    db.add(new_comment)
    db.commit()
    db.refresh(new_comment)

    return {
        "message": "Comment created successfully",
        "comment_id": new_comment.comment_id,
        "issue_id": new_comment.issue_id,
        "user_id": new_comment.user_id,
        "comment_text": new_comment.comment_text,
        "created_at": new_comment.created_at
    }

# -----------------------------
# GET ISSUE COMMENTS
# -----------------------------

@app.get("/issues/{issue_id}/comments")
def get_issue_comments(
    issue_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Check whether issue exists
    issue = db.query(Issue).filter(
        Issue.issue_id == issue_id
    ).first()

    if not issue:
        raise HTTPException(
            status_code=404,
            detail="Issue not found"
        )

    # Check project membership
    member = db.query(ProjectMember).filter(
        ProjectMember.project_id == issue.project_id,
        ProjectMember.user_id == current_user.user_id
    ).first()

    if not member:
        raise HTTPException(
            status_code=403,
            detail="You are not a member of this project"
        )

    comments = db.query(Comment).filter(
        Comment.issue_id == issue_id
    ).order_by(Comment.created_at.asc()).all()

    return [
        {
            "comment_id": comment.comment_id,
            "issue_id": comment.issue_id,
            "user_id": comment.user_id,
            "comment_text": comment.comment_text,
            "created_at": comment.created_at
        }
        for comment in comments
    ]

# -----------------------------
# RECORD ISSUE HISTORY
# -----------------------------

def record_issue_history(
    db: Session,
    issue_id: UUID,
    user_id: UUID,
    field_changed: str,
    old_value,
    new_value
):
    history = IssueHistory(
        issue_id=issue_id,
        changed_by=user_id,
        field_changed=field_changed,
        old_value=str(old_value) if old_value is not None else None,
        new_value=str(new_value) if new_value is not None else None
    )

    db.add(history)


@app.get("/projects/{project_id}/issues/{issue_id}/history")
def get_issue_history(
    project_id: UUID,
    issue_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    issue = db.query(Issue).filter(
        Issue.issue_id == issue_id,
        Issue.project_id == project_id
    ).first()

    if not issue:
        raise HTTPException(
            status_code=404,
            detail="Issue not found"
        )

    member = db.query(ProjectMember).filter(
        ProjectMember.project_id == project_id,
        ProjectMember.user_id == current_user.user_id
    ).first()

    if not member:
        raise HTTPException(
            status_code=403,
            detail="You are not a member of this project"
        )

    history_records = db.query(IssueHistory).filter(
        IssueHistory.issue_id == issue_id
    ).order_by(IssueHistory.changed_at.asc()).all()

    return [
        {
            "field_changed": record.field_changed,
            "old_value": record.old_value,
            "new_value": record.new_value,
            "changed_by": str(record.changed_by),
            "changed_at": record.changed_at
        }
        for record in history_records
    ]


# =====================================================
# 1. ISSUE RESOLUTION APIs
# =====================================================

@app.post("/issues/{issue_id}/resolution", status_code=201)
def create_issue_resolution(
    issue_id: UUID,
    resolution_data: IssueResolutionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    issue = db.query(Issue).filter(
        Issue.issue_id == issue_id
    ).first()

    if not issue:
        raise HTTPException(404, "Issue not found")

    member = db.query(ProjectMember).filter(
        ProjectMember.project_id == issue.project_id,
        ProjectMember.user_id == current_user.user_id
    ).first()

    if not member:
        raise HTTPException(403, "Not a project member")

    existing = db.query(IssueResolution).filter(
        IssueResolution.issue_id == issue_id
    ).first()

    if existing:
        raise HTTPException(409, "Resolution already exists")

    resolution = IssueResolution(
        issue_id=issue_id,
        resolved_by=current_user.user_id,
        root_cause=resolution_data.root_cause,
        debugging_steps=resolution_data.debugging_steps,
        solution_description=resolution_data.solution_description
    )

    db.add(resolution)
    db.commit()
    db.refresh(resolution)

    return {
        "message": "Resolution saved successfully",
        "resolution_id": str(resolution.resolution_id)
    }


@app.get("/issues/{issue_id}/resolution")
def get_issue_resolution(
    issue_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    issue = db.query(Issue).filter(
        Issue.issue_id == issue_id
    ).first()

    if not issue:
        raise HTTPException(404, "Issue not found")

    member = db.query(ProjectMember).filter(
        ProjectMember.project_id == issue.project_id,
        ProjectMember.user_id == current_user.user_id
    ).first()

    if not member:
        raise HTTPException(403, "Not a project member")

    resolution = db.query(IssueResolution).filter(
        IssueResolution.issue_id == issue_id
    ).first()

    if not resolution:
        raise HTTPException(404, "Resolution not found")

    return {
        "resolution_id": str(resolution.resolution_id),
        "issue_id": str(resolution.issue_id),
        "root_cause": resolution.root_cause,
        "debugging_steps": resolution.debugging_steps,
        "solution_description": resolution.solution_description,
        "is_verified": resolution.is_verified,
        "resolved_at": resolution.resolved_at
    }


@app.patch("/issues/{issue_id}/resolution/verify")
def verify_issue_resolution(
    issue_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    issue = db.query(Issue).filter(
        Issue.issue_id == issue_id
    ).first()

    if not issue:
        raise HTTPException(404, "Issue not found")

    member = db.query(ProjectMember).filter(
        ProjectMember.project_id == issue.project_id,
        ProjectMember.user_id == current_user.user_id
    ).first()

    if not member:
        raise HTTPException(403, "Not a project member")

    resolution = db.query(IssueResolution).filter(
        IssueResolution.issue_id == issue_id
    ).first()

    if not resolution:
        raise HTTPException(404, "Resolution not found")

    resolution.is_verified = True
    db.commit()

    return {"message": "Resolution verified successfully"}


# =====================================================
# 2. ISSUE ATTACHMENT APIs
# =====================================================

@app.post("/issues/{issue_id}/attachments", status_code=201)
def add_issue_attachment(
    issue_id: UUID,
    data: AttachmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    issue = db.query(Issue).filter(
        Issue.issue_id == issue_id
    ).first()

    if not issue:
        raise HTTPException(404, "Issue not found")

    member = db.query(ProjectMember).filter(
        ProjectMember.project_id == issue.project_id,
        ProjectMember.user_id == current_user.user_id
    ).first()

    if not member:
        raise HTTPException(403, "Not a project member")

    attachment = IssueAttachment(
        issue_id=issue_id,
        uploaded_by=current_user.user_id,
        file_name=data.file_name,
        file_path=data.file_path,
        file_type=data.file_type
    )

    db.add(attachment)
    db.commit()
    db.refresh(attachment)

    return {
        "message": "Attachment details saved",
        "attachment_id": str(attachment.attachment_id)
    }


@app.get("/issues/{issue_id}/attachments")
def get_issue_attachments(
    issue_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    issue = db.query(Issue).filter(
        Issue.issue_id == issue_id
    ).first()

    if not issue:
        raise HTTPException(404, "Issue not found")

    member = db.query(ProjectMember).filter(
        ProjectMember.project_id == issue.project_id,
        ProjectMember.user_id == current_user.user_id
    ).first()

    if not member:
        raise HTTPException(403, "Not a project member")

    attachments = db.query(IssueAttachment).filter(
        IssueAttachment.issue_id == issue_id
    ).all()

    return [
        {
            "attachment_id": str(a.attachment_id),
            "file_name": a.file_name,
            "file_path": a.file_path,
            "file_type": a.file_type,
            "uploaded_at": a.uploaded_at
        }
        for a in attachments
    ]


# =====================================================
# 3. NOTIFICATION APIs
# =====================================================

@app.post("/notifications", status_code=201)
def create_notification(
    data: NotificationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if data.issue_id:
        issue = db.query(Issue).filter(
            Issue.issue_id == data.issue_id
        ).first()

        if not issue:
            raise HTTPException(404, "Issue not found")

        member = db.query(ProjectMember).filter(
            ProjectMember.project_id == issue.project_id,
            ProjectMember.user_id == current_user.user_id
        ).first()

        if not member:
            raise HTTPException(403, "Not a project member")

    notification = Notification(
        user_id=current_user.user_id,
        issue_id=data.issue_id,
        message=data.message,
        notification_type=data.notification_type
    )

    db.add(notification)
    db.commit()
    db.refresh(notification)

    return {
        "message": "Notification created",
        "notification_id": str(notification.notification_id)
    }


@app.get("/notifications/")
def get_notifications(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    notifications = db.query(Notification).filter(
        Notification.user_id == current_user.user_id
    ).order_by(Notification.created_at.desc()).all()

    return [
        {
            "notification_id": str(n.notification_id),
            "issue_id": str(n.issue_id) if n.issue_id else None,
            "message": n.message,
            "notification_type": n.notification_type,
            "is_read": n.is_read,
            "created_at": n.created_at
        }
        for n in notifications
    ]


@app.patch("/notifications/{notification_id}/read")
def mark_notification_read(
    notification_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    notification = db.query(Notification).filter(
        Notification.notification_id == notification_id,
        Notification.user_id == current_user.user_id
    ).first()

    if not notification:
        raise HTTPException(404, "Notification not found")

    notification.is_read = True
    db.commit()

    return {"message": "Notification marked as read"}


# =====================================================
# 4. AI RECOMMENDATION APIs
# =====================================================

@app.post("/issues/{issue_id}/ai-recommendations", status_code=201)
def create_ai_recommendation(
    issue_id: UUID,
    data: RecommendationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    issue = db.query(Issue).filter(
        Issue.issue_id == issue_id
    ).first()

    if not issue:
        raise HTTPException(404, "Issue not found")

    member = db.query(ProjectMember).filter(
        ProjectMember.project_id == issue.project_id,
        ProjectMember.user_id == current_user.user_id
    ).first()

    if not member:
        raise HTTPException(403, "Not a project member")

    recommendation = AIRecommendation(
        issue_id=issue_id,
        predicted_severity=data.predicted_severity,
        suggested_priority=data.suggested_priority,
        possible_root_cause=data.possible_root_cause,
        suggested_solution=data.suggested_solution,
        confidence_score=data.confidence_score
    )

    db.add(recommendation)
    db.commit()
    db.refresh(recommendation)

    return {
        "message": "AI recommendation saved",
        "recommendation_id": str(recommendation.recommendation_id)
    }


@app.get("/issues/{issue_id}/ai-recommendations")
def get_ai_recommendations(
    issue_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    issue = db.query(Issue).filter(
        Issue.issue_id == issue_id
    ).first()

    if not issue:
        raise HTTPException(404, "Issue not found")

    member = db.query(ProjectMember).filter(
        ProjectMember.project_id == issue.project_id,
        ProjectMember.user_id == current_user.user_id
    ).first()

    if not member:
        raise HTTPException(403, "Not a project member")

    recommendations = db.query(AIRecommendation).filter(
        AIRecommendation.issue_id == issue_id
    ).order_by(AIRecommendation.created_at.desc()).all()

    return [
        {
            "recommendation_id": str(r.recommendation_id),
            "predicted_severity": r.predicted_severity,
            "suggested_priority": r.suggested_priority,
            "possible_root_cause": r.possible_root_cause,
            "suggested_solution": r.suggested_solution,
            "confidence_score": float(r.confidence_score)
                if r.confidence_score is not None else None,
            "created_at": r.created_at
        }
        for r in recommendations
    ]


# =====================================================
# 5. SPRINT MANAGEMENT APIs
# =====================================================

@app.post("/projects/{project_id}/sprints", status_code=201)
def create_sprint(
    project_id: UUID,
    data: SprintCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = db.query(Project).filter(
        Project.project_id == project_id
    ).first()

    if not project:
        raise HTTPException(404, "Project not found")

    member = db.query(ProjectMember).filter(
        ProjectMember.project_id == project_id,
        ProjectMember.user_id == current_user.user_id
    ).first()

    if not member:
        raise HTTPException(403, "Not a project member")

    if data.end_date < data.start_date:
        raise HTTPException(400, "End date cannot be before start date")

    sprint = Sprint(
        project_id=project_id,
        sprint_name=data.sprint_name,
        goal=data.goal,
        start_date=data.start_date,
        end_date=data.end_date,
        status=data.status
    )

    db.add(sprint)
    db.commit()
    db.refresh(sprint)

    return {
        "message": "Sprint created successfully",
        "sprint_id": str(sprint.sprint_id),
        "sprint_name": sprint.sprint_name
    }


@app.get("/projects/{project_id}/sprints")
def get_sprints(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    member = db.query(ProjectMember).filter(
        ProjectMember.project_id == project_id,
        ProjectMember.user_id == current_user.user_id
    ).first()

    if not member:
        raise HTTPException(403, "Not a project member")

    sprints = db.query(Sprint).filter(
        Sprint.project_id == project_id
    ).order_by(Sprint.start_date.asc()).all()

    return [
        {
            "sprint_id": str(s.sprint_id),
            "sprint_name": s.sprint_name,
            "goal": s.goal,
            "start_date": s.start_date,
            "end_date": s.end_date,
            "status": s.status
        }
        for s in sprints
    ]


# =====================================================
# 6. RELEASE MANAGEMENT APIs
# =====================================================

@app.post("/projects/{project_id}/releases", status_code=201)
def create_release(
    project_id: UUID,
    data: ReleaseCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = db.query(Project).filter(
        Project.project_id == project_id
    ).first()

    if not project:
        raise HTTPException(404, "Project not found")

    member = db.query(ProjectMember).filter(
        ProjectMember.project_id == project_id,
        ProjectMember.user_id == current_user.user_id
    ).first()

    if not member:
        raise HTTPException(403, "Not a project member")

    existing = db.query(Release).filter(
        Release.project_id == project_id,
        Release.version_number == data.version_number
    ).first()

    if existing:
        raise HTTPException(409, "Release version already exists")

    release = Release(
        project_id=project_id,
        version_number=data.version_number,
        release_name=data.release_name,
        description=data.description,
        release_date=data.release_date,
        status=data.status
    )

    db.add(release)
    db.commit()
    db.refresh(release)

    return {
        "message": "Release created successfully",
        "release_id": str(release.release_id),
        "version_number": release.version_number
    }


@app.get("/projects/{project_id}/releases")
def get_releases(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    member = db.query(ProjectMember).filter(
        ProjectMember.project_id == project_id,
        ProjectMember.user_id == current_user.user_id
    ).first()

    if not member:
        raise HTTPException(403, "Not a project member")

    releases = db.query(Release).filter(
        Release.project_id == project_id
    ).order_by(Release.created_at.desc()).all()

    return [
        {
            "release_id": str(r.release_id),
            "version_number": r.version_number,
            "release_name": r.release_name,
            "description": r.description,
            "release_date": r.release_date,
            "status": r.status
        }
        for r in releases
    ]


# =====================================================
# 7. ASSIGN ISSUES TO SPRINTS AND RELEASES
# =====================================================

@app.patch("/issues/{issue_id}/planning")
def update_issue_planning(
    issue_id: UUID,
    data: IssuePlanningUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    issue = db.query(Issue).filter(
        Issue.issue_id == issue_id
    ).first()

    if not issue:
        raise HTTPException(404, "Issue not found")

    member = db.query(ProjectMember).filter(
        ProjectMember.project_id == issue.project_id,
        ProjectMember.user_id == current_user.user_id
    ).first()

    if not member:
        raise HTTPException(403, "Not a project member")

    update_data = data.model_dump(exclude_unset=True)

    if "sprint_id" in update_data and data.sprint_id is not None:
        sprint = db.query(Sprint).filter(
            Sprint.sprint_id == data.sprint_id,
            Sprint.project_id == issue.project_id
        ).first()

        if not sprint:
            raise HTTPException(400, "Sprint does not belong to this project")

    if "release_id" in update_data and data.release_id is not None:
        release = db.query(Release).filter(
            Release.release_id == data.release_id,
            Release.project_id == issue.project_id
        ).first()

        if not release:
            raise HTTPException(400, "Release does not belong to this project")

    for key, value in update_data.items():
        setattr(issue, key, value)

    db.commit()
    db.refresh(issue)

    return {
        "message": "Issue planning updated successfully",
        "issue_id": str(issue.issue_id),
        "sprint_id": str(issue.sprint_id) if issue.sprint_id else None,
        "release_id": str(issue.release_id) if issue.release_id else None
    }


# 