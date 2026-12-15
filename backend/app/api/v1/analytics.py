
from pathlib import Path
import sys
from uuid import UUID

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session, joinedload
from ...db.session import get_db
from ...models import Issue, Sprint, Release
from ...schemas.analytics import AnalyticsResponse
from ..deps import get_current_user, ensure_project_access

_REPO_ROOT = Path(__file__).resolve().parents[4]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from analytics.metrics import calculate_defect_metrics
from analytics.reports import generate_csv_report


router = APIRouter(
    prefix="/projects/{project_id}/analytics",
    tags=["Analytics"],
)


@router.get("", response_model=AnalyticsResponse)
def get_project_analytics(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    ensure_project_access(db, project_id, current_user)

    issues = (
        db.query(Issue)
        .options(joinedload(Issue.resolution))
        .filter(Issue.project_id == project_id)
        .all()
    )

    metrics = calculate_defect_metrics(issues)

    sprints = db.query(Sprint).filter(
        Sprint.project_id == project_id
    ).all()

    sprint_breakdown = []

    for sprint in sprints:
        sprint_issues = [
            issue for issue in issues
            if issue.sprint_id == sprint.sprint_id
        ]

        sprint_breakdown.append({
            "sprint_id": str(sprint.sprint_id),
            "sprint_name": sprint.sprint_name,
            "total_issues": len(sprint_issues),
            "resolved_issues": sum(
                issue.status in ("resolved", "closed")
                for issue in sprint_issues
            ),
            "status": sprint.status,
        })

    releases = db.query(Release).filter(
        Release.project_id == project_id
    ).all()

    release_breakdown = []

    for release in releases:
        release_issues = [
            issue for issue in issues
            if issue.release_id == release.release_id
        ]

        release_breakdown.append({
            "release_id": str(release.release_id),
            "version_number": release.version_number,
            "release_name": release.release_name,
            "total_issues": len(release_issues),
            "resolved_issues": sum(
                issue.status in ("resolved", "closed")
                for issue in release_issues
            ),
            "status": release.status,
        })

    return {
        "total_issues": metrics["total_defects"],
        "status_counts": metrics["status_counts"],
        "severity_counts": metrics["severity_counts"],
        "priority_counts": metrics["priority_counts"],
        "resolution_rate": metrics["resolution_rate"],
        "average_resolution_hours": metrics[
            "average_resolution_hours"
        ],
        "daily_trends": metrics["daily_trends"],
        "sprint_breakdown": sprint_breakdown,
        "release_breakdown": release_breakdown,
    }


@router.get("/export.csv")
def export_project_analytics_csv(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    ensure_project_access(db, project_id, current_user)

    issues = (
        db.query(Issue)
        .options(joinedload(Issue.resolution))
        .filter(Issue.project_id == project_id)
        .all()
    )

    csv_content = generate_csv_report(issues)

    return StreamingResponse(
        iter([csv_content]),
        media_type="text/csv",
        headers={
            "Content-Disposition":
                'attachment; filename="bugflow-project-report.csv"'
        },
    )
