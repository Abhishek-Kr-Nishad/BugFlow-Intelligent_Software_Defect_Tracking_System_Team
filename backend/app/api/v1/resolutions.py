from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ...db.session import get_db
from ...models.issue import Issue
from ...models.issue_resolution import IssueResolution
from ...models.user import User
from ...schemas.resolution import (
    ResolutionCreate,
    ResolutionUpdate,
    ResolutionResponse,
)
from ..deps import ensure_project_access, get_current_user

router = APIRouter(tags=["Issue Resolutions"])


def _get_issue_with_access(
    db: Session,
    issue_id: UUID,
    current_user: User,
) -> Issue:
    issue = (
        db.query(Issue)
        .filter(Issue.issue_id == issue_id)
        .first()
    )

    if issue is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Issue not found.",
        )

    ensure_project_access(db, issue.project_id, current_user)
    return issue


@router.post(
    "/issues/{issue_id}/resolution",
    response_model=ResolutionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_resolution(
    issue_id: UUID,
    payload: ResolutionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> IssueResolution:
    """Create a resolution for an issue."""

    issue = _get_issue_with_access(db, issue_id, current_user)

    existing = (
        db.query(IssueResolution)
        .filter(IssueResolution.issue_id == issue_id)
        .first()
    )

    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A resolution already exists for this issue.",
        )

    resolution = IssueResolution(
        issue_id=issue_id,
        resolved_by=current_user.user_id,
        **payload.model_dump(),
    )

    issue.status = "resolved"

    db.add(resolution)
    db.commit()
    db.refresh(resolution)

    return resolution


@router.get(
    "/issues/{issue_id}/resolution",
    response_model=ResolutionResponse,
)
def get_resolution(
    issue_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> IssueResolution:
    """Retrieve the resolution of an issue."""

    _get_issue_with_access(db, issue_id, current_user)

    resolution = (
        db.query(IssueResolution)
        .filter(IssueResolution.issue_id == issue_id)
        .first()
    )

    if resolution is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resolution not found.",
        )

    return resolution


@router.patch(
    "/issues/{issue_id}/resolution",
    response_model=ResolutionResponse,
)
def update_resolution(
    issue_id: UUID,
    payload: ResolutionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> IssueResolution:
    """Update an existing issue resolution."""

    _get_issue_with_access(db, issue_id, current_user)

    resolution = (
        db.query(IssueResolution)
        .filter(IssueResolution.issue_id == issue_id)
        .first()
    )

    if resolution is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resolution not found.",
        )

    updates = payload.model_dump(exclude_unset=True)

    if updates.get("is_verified") is True:
        issue = db.query(Issue).filter(Issue.issue_id == issue_id).first()
        ensure_project_access(
            db,
            issue.project_id,
            current_user,
            require_manager=True,
        )

    for field, value in updates.items():
        setattr(resolution, field, value)

    db.commit()
    db.refresh(resolution)

    return resolution
