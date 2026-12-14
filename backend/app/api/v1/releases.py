from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ...db.session import get_db
from ...models.release import Release
from ...models.user import User
from ...schemas.release import ReleaseCreate, ReleaseUpdate, ReleaseResponse
from ..deps import ensure_project_access, get_current_user

router = APIRouter(
    prefix="/projects/{project_id}/releases",
    tags=["Releases"],
)


def get_release_or_404(
    db: Session, project_id: UUID, release_id: UUID
) -> Release:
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
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Release not found.",
        )

    return release


@router.post(
    "",
    response_model=ReleaseResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_release(
    project_id: UUID,
    payload: ReleaseCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Release:
    ensure_project_access(db, project_id, current_user, require_manager=True)

    release = Release(
        project_id=project_id,
        **payload.model_dump(),
    )

    db.add(release)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A release with this version already exists in this project.",
        )

    db.refresh(release)
    return release


@router.get("", response_model=List[ReleaseResponse])
def list_releases(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> List[Release]:
    ensure_project_access(db, project_id, current_user)

    return (
        db.query(Release)
        .filter(Release.project_id == project_id)
        .order_by(Release.release_date.desc(), Release.created_at.desc())
        .all()
    )


@router.get("/{release_id}", response_model=ReleaseResponse)
def get_release(
    project_id: UUID,
    release_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Release:
    ensure_project_access(db, project_id, current_user)
    return get_release_or_404(db, project_id, release_id)


@router.patch("/{release_id}", response_model=ReleaseResponse)
def update_release(
    project_id: UUID,
    release_id: UUID,
    payload: ReleaseUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Release:
    ensure_project_access(db, project_id, current_user, require_manager=True)

    release = get_release_or_404(db, project_id, release_id)

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(release, field, value)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A release with this version already exists in this project.",
        )

    db.refresh(release)
    return release


@router.delete("/{release_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_release(
    project_id: UUID,
    release_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ensure_project_access(db, project_id, current_user, require_manager=True)

    release = get_release_or_404(db, project_id, release_id)

    db.delete(release)
    db.commit()
    return None