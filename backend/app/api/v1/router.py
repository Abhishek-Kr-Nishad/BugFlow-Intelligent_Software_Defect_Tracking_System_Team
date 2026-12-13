from fastapi import APIRouter

from . import auth, issues, notifications, projects, resolutions, sprints

api_router = APIRouter()

api_router.include_router(auth.router)
api_router.include_router(projects.router)
api_router.include_router(issues.router)
api_router.include_router(sprints.router)
api_router.include_router(resolutions.router)
api_router.include_router(notifications.router)