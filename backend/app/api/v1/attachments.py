from pathlib import Path
from typing import List
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from ...core.config import settings
from ...db.session import get_db
from ...models.issue_attachment import IssueAttachment
from ...models.user import User
from ...schemas.attachment import AttachmentResponse
from ..deps import ensure_issue_access, ensure_project_access, get_current_user

router = APIRouter(tags=["Issue Attachments"])

ALLOWED_ATTACHMENT_EXTENSIONS = {
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
    ".pdf",
    ".txt",
    ".log",
    ".md",
    ".csv",
    ".json",
    ".zip",
}

_CHUNK_SIZE = 64 * 1024


def _upload_root() -> Path:
    """Return resolved root directory for issue attachment storage."""
    return Path(settings.UPLOAD_DIR).resolve()


def _sanitize_filename(raw_name: str | None) -> tuple[str, str]:
    """Validate and extract a safe basename and allowed lowercase extension."""
    normalized = (raw_name or "").replace("\\", "/").strip()
    safe_name = Path(normalized).name
    if not safe_name or safe_name in (".", ".."):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid attachment filename.",
        )

    ext = Path(safe_name).suffix.lower()
    if ext not in ALLOWED_ATTACHMENT_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{ext or 'none'}'. Allowed: {', '.join(sorted(ALLOWED_ATTACHMENT_EXTENSIONS))}.",
        )
    return safe_name[:255], ext


async def _read_bounded_upload(upload: UploadFile) -> bytes:
    """Read upload stream cleanly while enforcing size bounds."""
    max_bytes = settings.MAX_ATTACHMENT_BYTES
    chunks: list[bytes] = []
    total = 0

    while True:
        chunk = await upload.read(_CHUNK_SIZE)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                detail=f"Attachment exceeds maximum allowed size of {max_bytes // (1024 * 1024)} MB.",
            )
        chunks.append(chunk)

    if total == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file cannot be empty.",
        )
    return b"".join(chunks)


def _get_attachment_or_404(
    db: Session,
    issue_id: UUID,
    attachment_id: UUID,
) -> IssueAttachment:
    """Fetch attachment scoped to an issue or raise 404."""
    attachment = (
        db.query(IssueAttachment)
        .filter(
            IssueAttachment.attachment_id == attachment_id,
            IssueAttachment.issue_id == issue_id,
        )
        .first()
    )
    if attachment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Attachment not found.",
        )
    return attachment


@router.post(
    "/issues/{issue_id}/attachments",
    response_model=AttachmentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_issue_attachment(
    issue_id: UUID,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AttachmentResponse:
    """Upload a validated file attachment for an issue."""
    ensure_issue_access(db, issue_id, current_user)
    safe_name, ext = _sanitize_filename(file.filename)
    content = await _read_bounded_upload(file)

    root = _upload_root()
    issue_dir = (root / str(issue_id)).resolve()
    if not issue_dir.is_relative_to(root):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid upload path.",
        )

    issue_dir.mkdir(parents=True, exist_ok=True)
    storage_name = f"{uuid4().hex}{ext}"
    dest_path = (issue_dir / storage_name).resolve()
    dest_path.write_bytes(content)

    attachment = IssueAttachment(
        issue_id=issue_id,
        uploaded_by=current_user.user_id,
        file_name=safe_name,
        file_path=str(Path(str(issue_id)) / storage_name),
        file_type=(file.content_type or "application/octet-stream")[:100],
    )
    try:
        db.add(attachment)
        db.commit()
        db.refresh(attachment)
    except Exception:
        dest_path.unlink(missing_ok=True)
        raise

    return AttachmentResponse(
        attachment_id=attachment.attachment_id,
        issue_id=attachment.issue_id,
        uploaded_by=attachment.uploaded_by,
        uploader_name=current_user.name,
        file_name=attachment.file_name,
        file_type=attachment.file_type,
        uploaded_at=attachment.uploaded_at,
    )


@router.get(
    "/issues/{issue_id}/attachments",
    response_model=List[AttachmentResponse],
)
def list_issue_attachments(
    issue_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> List[AttachmentResponse]:
    """List attachments associated with an issue, newest first."""
    ensure_issue_access(db, issue_id, current_user)
    rows = (
        db.query(IssueAttachment, User.name)
        .join(User, IssueAttachment.uploaded_by == User.user_id)
        .filter(IssueAttachment.issue_id == issue_id)
        .order_by(IssueAttachment.uploaded_at.desc())
        .all()
    )
    return [
        AttachmentResponse(
            attachment_id=attachment.attachment_id,
            issue_id=attachment.issue_id,
            uploaded_by=attachment.uploaded_by,
            uploader_name=uploader_name,
            file_name=attachment.file_name,
            file_type=attachment.file_type,
            uploaded_at=attachment.uploaded_at,
        )
        for attachment, uploader_name in rows
    ]


@router.get("/issues/{issue_id}/attachments/{attachment_id}/download")
def download_issue_attachment(
    issue_id: UUID,
    attachment_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> FileResponse:
    """Download an issue attachment safely within the upload root."""
    ensure_issue_access(db, issue_id, current_user)
    attachment = _get_attachment_or_404(db, issue_id, attachment_id)

    root = _upload_root()
    resolved = (root / attachment.file_path).resolve()
    if not resolved.is_relative_to(root) or not resolved.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Stored attachment file could not be found.",
        )

    return FileResponse(
        path=resolved,
        filename=attachment.file_name,
        media_type=attachment.file_type or "application/octet-stream",
    )


@router.delete("/issues/{issue_id}/attachments/{attachment_id}")
def delete_issue_attachment(
    issue_id: UUID,
    attachment_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, str]:
    """Delete an attachment (permitted for uploader, admin, or project manager)."""
    issue = ensure_issue_access(db, issue_id, current_user)
    attachment = _get_attachment_or_404(db, issue_id, attachment_id)

    if attachment.uploaded_by != current_user.user_id:
        ensure_project_access(db, issue.project_id, current_user, require_manager=True)

    root = _upload_root()
    resolved = (root / attachment.file_path).resolve()

    db.delete(attachment)
    db.commit()

    if resolved.is_relative_to(root):
        resolved.unlink(missing_ok=True)

    return {"message": "Attachment deleted successfully."}
