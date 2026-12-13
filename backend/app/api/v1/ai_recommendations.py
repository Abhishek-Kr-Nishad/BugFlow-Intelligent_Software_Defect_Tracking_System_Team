from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ...db.session import get_db
from ...models.ai_recommendation import AIRecommendation
from ...models.issue import IssueHistory
from ...models.user import User
from ...schemas.ai_recommendation import AIRecommendationResponse
from ...schemas.issue import IssueResponse
from ...services.ai_triage import generate_triage_recommendation
from ..deps import ensure_issue_access, get_current_user

router = APIRouter(tags=["AI Triage"])


@router.post(
    "/issues/{issue_id}/ai-recommendations",
    response_model=AIRecommendationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_ai_recommendation(
    issue_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AIRecommendation:
    """Analyze an issue and store a new AI triage recommendation."""
    issue = ensure_issue_access(db, issue_id, current_user)
    triage = generate_triage_recommendation(db, issue)

    recommendation = AIRecommendation(
        issue_id=issue.issue_id,
        predicted_severity=triage["predicted_severity"],
        suggested_priority=triage["suggested_priority"],
        possible_root_cause=triage["possible_root_cause"],
        suggested_solution=triage["suggested_solution"],
        confidence_score=triage["confidence_score"],
    )
    db.add(recommendation)
    db.commit()
    db.refresh(recommendation)
    return recommendation


@router.get(
    "/issues/{issue_id}/ai-recommendations",
    response_model=List[AIRecommendationResponse],
)
def list_ai_recommendations(
    issue_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> List[AIRecommendation]:
    """List AI triage recommendations generated for an issue, newest first."""
    ensure_issue_access(db, issue_id, current_user)
    return (
        db.query(AIRecommendation)
        .filter(AIRecommendation.issue_id == issue_id)
        .order_by(AIRecommendation.created_at.desc())
        .all()
    )


@router.get(
    "/issues/{issue_id}/ai-recommendations/latest",
    response_model=AIRecommendationResponse,
)
def get_latest_ai_recommendation(
    issue_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AIRecommendation:
    """Retrieve the latest AI triage recommendation for an issue."""
    ensure_issue_access(db, issue_id, current_user)
    latest = (
        db.query(AIRecommendation)
        .filter(AIRecommendation.issue_id == issue_id)
        .order_by(AIRecommendation.created_at.desc())
        .first()
    )
    if latest is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No AI triage recommendations found for this issue.",
        )
    return latest


@router.post(
    "/issues/{issue_id}/ai-recommendations/{recommendation_id}/apply",
    response_model=IssueResponse,
)
def apply_ai_recommendation(
    issue_id: UUID,
    recommendation_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> IssueResponse:
    """Apply predicted severity and priority from a stored AI recommendation."""
    issue = ensure_issue_access(db, issue_id, current_user)
    recommendation = (
        db.query(AIRecommendation)
        .filter(
            AIRecommendation.recommendation_id == recommendation_id,
            AIRecommendation.issue_id == issue_id,
        )
        .first()
    )
    if recommendation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="AI recommendation not found.",
        )

    changes = {
        "severity": recommendation.predicted_severity,
        "priority": recommendation.suggested_priority,
    }
    for field, new_value in changes.items():
        if new_value is None:
            continue
        old_value = getattr(issue, field)
        if old_value != new_value:
            db.add(
                IssueHistory(
                    issue_id=issue.issue_id,
                    changed_by=current_user.user_id,
                    field_changed=field,
                    old_value=str(old_value) if old_value is not None else None,
                    new_value=str(new_value),
                )
            )
            setattr(issue, field, new_value)

    db.commit()
    db.refresh(issue)
    return issue
