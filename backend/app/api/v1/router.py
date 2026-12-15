
from fastapi import APIRouter

from . import (
    ai_recommendations,
    analytics,
    attachments,
    auth,
    issues,
    notifications,
    projects,
    releases,
    resolutions,
    sprints,
)

api_router = APIRouter()

api_router.include_router(auth.router)
api_router.include_router(projects.router)
api_router.include_router(issues.router)
api_router.include_router(sprints.router)
api_router.include_router(releases.router)
api_router.include_router(resolutions.router)
api_router.include_router(notifications.router)
api_router.include_router(attachments.router)
api_router.include_router(ai_recommendations.router)
api_router.include_router(analytics.router)
