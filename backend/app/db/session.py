from typing import Generator, Optional, Tuple

from fastapi import HTTPException, status
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from ..core.config import settings


def _build_engine() -> Optional[Engine]:
    db_url = settings.resolved_database_url
    if not db_url:
        return None
    connect_args = {"check_same_thread": False} if str(db_url).startswith("sqlite") else {}
    return create_engine(
        db_url,
        pool_pre_ping=True,
        connect_args=connect_args,
    )


engine: Optional[Engine] = _build_engine()
SessionLocal: Optional[sessionmaker[Session]] = (
    sessionmaker(autocommit=False, autoflush=False, bind=engine)
    if engine is not None
    else None
)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a SQLAlchemy database session."""
    if SessionLocal is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is not configured. Configure DATABASE_URL or DB_* settings in backend/.env.",
        )
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_db_connection() -> Tuple[bool, str]:
    """Verify PostgreSQL connectivity by executing SELECT 1."""
    if engine is None:
        return False, "Database URL is not configured (set DATABASE_URL or DB_* in backend/.env)."
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True, "Database connection successful."
    except SQLAlchemyError as exc:
        return False, f"Database connection failed: {exc.__class__.__name__}"
