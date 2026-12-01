from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .api.v1.router import api_router
from .core.config import settings
from .db.session import check_db_connection

app = FastAPI(
    title=settings.APP_NAME,
    description=settings.APP_DESCRIPTION,
    version=settings.APP_VERSION,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {"message": "Welcome to BugFlow API"}


@app.get("/health")
def health_check():
    return {"status": "healthy", "message": "BugFlow API is running smoothly."}


@app.get("/health/db")
def database_health_check():
    ok, message = check_db_connection()
    if not ok:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "unavailable", "message": message},
        )
    return {"status": "healthy", "message": message}


app.include_router(api_router, prefix="/api/v1")
