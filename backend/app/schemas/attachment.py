from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class AttachmentResponse(BaseModel):
    """Serialized issue attachment metadata returned by the API."""

    attachment_id: UUID
    issue_id: UUID
    uploaded_by: UUID
    uploader_name: Optional[str] = None
    file_name: str
    file_type: Optional[str] = None
    uploaded_at: datetime

    model_config = ConfigDict(from_attributes=True)
