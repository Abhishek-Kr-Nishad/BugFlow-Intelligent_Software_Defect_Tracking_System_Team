
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from ...db.session import get_db
from ...models.issue import Comment, Issue, IssueHistory
from ...models.notification import Notification
from ...models.project import ProjectMember
from ...models.sprint import Sprint
from ...models.release import Release
from ...models.user import User
from ...schemas.issue import (
    CommentCreate,
    CommentResponse,
    IssueCreate,
    IssueHistoryResponse,
    IssuePriority,
    IssueResponse,
    IssueSeverity,
    IssueStatus,
    IssueSummaryResponse,
    IssueType,
    IssueUpdate,
)
from ..deps import ensure_project_access, get_current_user

router = APIRouter(tags=["Issues & Collaboration"])


def _get_issue_with_access(
    db: Session,
    issue_id: UUID,
    current_user: User,
) -> Issue:
    issue = db.query(Issue).filter(Issue.issue_id == issue_id).first()
    if issue is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Issue not found.",
        )
    ensure_project_access(db, issue.project_id, current_user)
    return issue


def _validate_assignee(
    db: Session,
    project_id: UUID,
    assignee_id: UUID,
    actor: User,
) -> None:
    if actor.role not in ("admin", "project_manager"):
        membership = (
            db.query(ProjectMember)
            .filter(
                ProjectMember.project_id == project_id,
                ProjectMember.user_id == actor.user_id,
            )
            .first()
        )
        if membership is None or membership.role != "project_manager":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only admin or project manager can assign issues.",
            )

    assignee_member = (
        db.query(ProjectMember)
        .filter(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == assignee_id,
        )
        .first()
    )
    if assignee_member is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Assigned user must be a member of the project.",
        )


def _validate_sprint_release(
    db: Session,
    project_id: UUID,
    sprint_id: Optional[UUID] = None,
    release_id: Optional[UUID] = None,
) -> None:
    if sprint_id is not None:
        sprint = (
            db.query(Sprint)
            .filter(
                Sprint.sprint_id == sprint_id,
                Sprint.project_id == project_id,
            )
            .first()
        )
        if sprint is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Sprint does not exist in this project.",
            )

    if release_id is not None:
        release = (
            db.query(Release)
            .filter(
                Release.release_id == release_id,
                Release.project_id == project_id,
            )
            .first()
        )
        if release is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Release does not exist in this project.",
            )


@router.post(
    "/projects/{project_id}/issues",
    response_model=IssueResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_issue(
    project_id: UUID,
    payload: IssueCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Issue:
    """Create an issue and log its initial status history."""
    ensure_project_access(db, project_id, current_user)

    if payload.assigned_to is not None:
        _validate_assignee(db, project_id, payload.assigned_to, current_user)

    _validate_sprint_release(
        db,
        project_id,
        payload.sprint_id,
        payload.release_id,
    )

    issue = Issue(
        project_id=project_id,
        title=payload.title,
        description=payload.description,
        issue_type=payload.issue_type,
        severity=payload.severity,
        priority=payload.priority,
        status=payload.status,
        created_by=current_user.user_id,
        assigned_to=payload.assigned_to,
        sprint_id=payload.sprint_id,
        release_id=payload.release_id,
    )
    db.add(issue)
    db.flush()

    db.add(
        IssueHistory(
            issue_id=issue.issue_id,
            changed_by=current_user.user_id,
            field_changed="status",
            old_value=None,
            new_value=issue.status,
        )
    )

    if issue.assigned_to is not None:
        db.add(
            Notification(
                user_id=issue.assigned_to,
                issue_id=issue.issue_id,
                message=f"You have been assigned to issue: {issue.title}",
                notification_type="issue_assigned",
            )
        )

    db.commit()
    db.refresh(issue)
    return issue


@router.get(
    "/projects/{project_id}/issues",
    response_model=List[IssueResponse],
)
def list_project_issues(
    project_id: UUID,
    status_filter: Optional[IssueStatus] = Query(default=None, alias="status"),
    priority: Optional[IssuePriority] = Query(default=None),
    severity: Optional[IssueSeverity] = Query(default=None),
    issue_type: Optional[IssueType] = Query(default=None),
    assigned_to: Optional[UUID] = Query(default=None),
    sprint_id: Optional[UUID] = Query(default=None),
    release_id: Optional[UUID] = Query(default=None),
    search: Optional[str] = Query(default=None, min_length=1),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> List[Issue]:
    """List project issues with optional filters."""
    ensure_project_access(db, project_id, current_user)

    query = db.query(Issue).filter(Issue.project_id == project_id)

    if status_filter is not None:
        query = query.filter(Issue.status == status_filter)
    if priority is not None:
        query = query.filter(Issue.priority == priority)
    if severity is not None:
        query = query.filter(Issue.severity == severity)
    if issue_type is not None:
        query = query.filter(Issue.issue_type == issue_type)
    if assigned_to is not None:
        query = query.filter(Issue.assigned_to == assigned_to)
    if sprint_id is not None:
        query = query.filter(Issue.sprint_id == sprint_id)
    if release_id is not None:
        query = query.filter(Issue.release_id == release_id)

    if search is not None:
        pattern = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Issue.title.ilike(pattern),
                Issue.description.ilike(pattern),
            )
        )

    return query.order_by(Issue.created_at.desc()).all()


@router.get(
    "/projects/{project_id}/issues/summary",
    response_model=IssueSummaryResponse,
)
def get_project_issue_summary(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> IssueSummaryResponse:
    """Return aggregate defect metrics."""
    ensure_project_access(db, project_id, current_user)

    status_rows = (
        db.query(Issue.status, func.count(Issue.issue_id))
        .filter(Issue.project_id == project_id)
        .group_by(Issue.status)
        .all()
    )
    status_counts = {key or "unknown": count for key, count in status_rows}

    severity_rows = (
        db.query(Issue.severity, func.count(Issue.issue_id))
        .filter(Issue.project_id == project_id)
        .group_by(Issue.severity)
        .all()
    )
    by_severity = {s: 0 for s in ("critical", "high", "medium", "low")}
    for sev, count in severity_rows:
        if sev in by_severity:
            by_severity[sev] = count

    priority_rows = (
        db.query(Issue.priority, func.count(Issue.issue_id))
        .filter(Issue.project_id == project_id)
        .group_by(Issue.priority)
        .all()
    )
    by_priority = {p: 0 for p in ("urgent", "high", "medium", "low")}
    for prio, count in priority_rows:
        if prio in by_priority:
            by_priority[prio] = count

    total = sum(status_counts.values())

    return IssueSummaryResponse(
        project_id=project_id,
        total_issues=total,
        open_issues=status_counts.get("open", 0),
        in_progress_issues=status_counts.get("in_progress", 0),
        resolved_issues=status_counts.get("resolved", 0),
        closed_issues=status_counts.get("closed", 0),
        by_severity=by_severity,
        by_priority=by_priority,
    )


@router.get("/issues/{issue_id}", response_model=IssueResponse)
def get_issue(
    issue_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Issue:
    """Retrieve a single issue by ID."""
    return _get_issue_with_access(db, issue_id, current_user)


@router.patch("/issues/{issue_id}", response_model=IssueResponse)
def update_issue(
    issue_id: UUID,
    payload: IssueUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Issue:
    """Update issue attributes and record audit history."""
    issue = _get_issue_with_access(db, issue_id, current_user)
    updates = payload.model_dump(exclude_unset=True)

    if "assigned_to" in updates and updates["assigned_to"] is not None:
        _validate_assignee(
            db, issue.project_id, updates["assigned_to"], current_user
        )

    new_sprint_id = updates.get("sprint_id", issue.sprint_id)
    new_release_id = updates.get("release_id", issue.release_id)

    _validate_sprint_release(
        db,
        issue.project_id,
        new_sprint_id,
        new_release_id,
    )

    for field, new_value in updates.items():
        old_value = getattr(issue, field)

        if old_value != new_value:
            db.add(
                IssueHistory(
                    issue_id=issue.issue_id,
                    changed_by=current_user.user_id,
                    field_changed=field,
                    old_value=str(old_value) if old_value is not None else None,
                    new_value=str(new_value) if new_value is not None else None,
                )
            )

            setattr(issue, field, new_value)

            if field == "assigned_to" and new_value is not None:
                db.add(
                    Notification(
                        user_id=new_value,
                        issue_id=issue.issue_id,
                        message=f"You have been assigned to issue: {issue.title}",
                        notification_type="issue_assigned",
                    )
                )

    db.commit()
    db.refresh(issue)
    return issue


@router.get(
    "/issues/{issue_id}/history",
    response_model=List[IssueHistoryResponse],
)
def get_issue_history(
    issue_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> List[IssueHistory]:
    """Retrieve chronological issue history."""
    _get_issue_with_access(db, issue_id, current_user)

    return (
        db.query(IssueHistory)
        .filter(IssueHistory.issue_id == issue_id)
        .order_by(IssueHistory.changed_at.asc())
        .all()
    )


@router.post(
    "/issues/{issue_id}/comments",
    response_model=CommentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_comment(
    issue_id: UUID,
    payload: CommentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> CommentResponse:
    """Add a collaboration comment to an issue."""
    _get_issue_with_access(db, issue_id, current_user)

    comment = Comment(
        issue_id=issue_id,
        user_id=current_user.user_id,
        comment_text=payload.comment_text,
    )

    db.add(comment)
    db.commit()
    db.refresh(comment)

    return CommentResponse(
        comment_id=comment.comment_id,
        issue_id=comment.issue_id,
        user_id=comment.user_id,
        author_name=current_user.name,
        comment_text=comment.comment_text,
        created_at=comment.created_at,
    )


@router.get(
    "/issues/{issue_id}/comments",
    response_model=List[CommentResponse],
)
def list_issue_comments(
    issue_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> List[CommentResponse]:
    """List issue comments in chronological order."""
    _get_issue_with_access(db, issue_id, current_user)

    rows = (
        db.query(Comment, User.name)
        .join(User, Comment.user_id == User.user_id)
        .filter(Comment.issue_id == issue_id)
        .order_by(Comment.created_at.asc())
        .all()
    )

    return [
        CommentResponse(
            comment_id=comment.comment_id,
            issue_id=comment.issue_id,
            user_id=comment.user_id,
            author_name=author_name,
            comment_text=comment.comment_text,
            created_at=comment.created_at,
        )
        for comment, author_name in rows
    ]
