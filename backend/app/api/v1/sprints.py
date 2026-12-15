
from typing import List
from uuid import UUID
from sqlalchemy import func, Integer
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from ...db.session import get_db
from ...models.sprint import Sprint
from ...models.issue import Issue
from ...models.user import User
from ...schemas.sprint import SprintCreate, SprintUpdate, SprintResponse
from ..deps import ensure_project_access, get_current_user

router = APIRouter(
    prefix="/projects/{project_id}/sprints",
    tags=["Sprints"],
)


def get_sprint_or_404(
    db: Session, project_id: UUID, sprint_id: UUID
) -> Sprint:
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
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Sprint not found.",
        )
    return sprint


@router.post(
    "",
    response_model=SprintResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_sprint(
    project_id: UUID,
    payload: SprintCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Sprint:
    """Create a sprint in a project."""
    ensure_project_access(db, project_id, current_user, require_manager=True)

    if payload.end_date < payload.start_date:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Sprint end date cannot be before its start date.",
        )

    sprint = Sprint(
        project_id=project_id,
        **payload.model_dump(),
    )
    db.add(sprint)
    db.commit()
    db.refresh(sprint)
    return sprint


@router.get("", response_model=List[SprintResponse])
def list_sprints(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> List[Sprint]:
    """List all sprints belonging to a project."""
    ensure_project_access(db, project_id, current_user)

    return (
        db.query(Sprint)
        .filter(Sprint.project_id == project_id)
        .order_by(Sprint.start_date.desc())
        .all()
    )


@router.get("/{sprint_id}", response_model=SprintResponse)
def get_sprint(
    project_id: UUID,
    sprint_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Sprint:
    """Retrieve a sprint by ID."""
    ensure_project_access(db, project_id, current_user)
    return get_sprint_or_404(db, project_id, sprint_id)


@router.get("/{sprint_id}/summary")
def get_sprint_summary(
    project_id: UUID,
    sprint_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    """Return issue statistics and completion percentage for a sprint."""
    ensure_project_access(db, project_id, current_user)
    get_sprint_or_404(db, project_id, sprint_id)

    counts = (
        db.query(
            func.count(Issue.issue_id).label("total"),
            func.sum(
                func.cast(Issue.status == "open", Integer)
            ).label("open"),
            func.sum(
                func.cast(Issue.status == "in_progress", Integer)
            ).label("in_progress"),
            func.sum(
                func.cast(Issue.status == "resolved", Integer)
            ).label("resolved"),
            func.sum(
                func.cast(Issue.status == "closed", Integer)
            ).label("closed"),
        )
        .filter(
            Issue.project_id == project_id,
            Issue.sprint_id == sprint_id,
        )
        .one()
    )

    total = counts.total or 0
    open_count = counts.open or 0
    in_progress_count = counts.in_progress or 0
    resolved_count = counts.resolved or 0
    closed_count = counts.closed or 0

    completed = resolved_count + closed_count
    completion = round((completed / total) * 100, 2) if total else 0.0

    return {
        "sprint_id": str(sprint_id),
        "total_issues": total,
        "open_issues": open_count,
        "in_progress_issues": in_progress_count,
        "resolved_issues": resolved_count,
        "closed_issues": closed_count,
        "completion_percentage": completion,
    }


@router.patch("/{sprint_id}", response_model=SprintResponse)
def update_sprint(
    project_id: UUID,
    sprint_id: UUID,
    payload: SprintUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Sprint:
    """Update sprint details."""
    ensure_project_access(db, project_id, current_user, require_manager=True)
    sprint = get_sprint_or_404(db, project_id, sprint_id)

    updates = payload.model_dump(exclude_unset=True)

    new_start = updates.get("start_date", sprint.start_date)
    new_end = updates.get("end_date", sprint.end_date)

    if new_start is None or new_end is None or new_end < new_start:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Sprint end date cannot be before its start date.",
        )

    for field, value in updates.items():
        setattr(sprint, field, value)

    db.commit()
    db.refresh(sprint)
    return sprint


@router.delete("/{sprint_id}")
def delete_sprint(
    project_id: UUID,
    sprint_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, str]:
    """Delete a sprint."""
    ensure_project_access(db, project_id, current_user, require_manager=True)
    sprint = get_sprint_or_404(db, project_id, sprint_id)

    db.delete(sprint)
    db.commit()

    return {"message": "Sprint deleted successfully."}
