"""Document image storage with auto-expiry (compliance: 30 days unless the family saves it)."""

import logging
import uuid
from datetime import datetime, timedelta
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Document

log = logging.getLogger(__name__)


def documents_dir() -> Path:
    d = Path(get_settings().documents_dir)
    d.mkdir(parents=True, exist_ok=True)
    return d


def store_image(user_id: str, data: bytes, mime: str, now: datetime) -> Document:
    ext = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}.get(mime, "bin")
    name = f"{user_id}-{uuid.uuid4().hex}.{ext}"
    path = documents_dir() / name
    path.write_bytes(data)
    return Document(
        user_id=user_id,
        storage_path=str(path),
        created_at=now,
        expires_at=now + timedelta(days=get_settings().document_retention_days),
    )


def expire_documents(db: Session, now: datetime) -> int:
    stmt = select(Document).where(
        Document.saved.is_(False), Document.expires_at.is_not(None), Document.expires_at <= now
    )
    n = 0
    for doc in db.scalars(stmt):
        try:
            Path(doc.storage_path).unlink(missing_ok=True)
        except OSError:
            log.warning("could not delete %s", doc.storage_path)
        doc.storage_path = ""
        doc.expires_at = None  # keep the row (extracted_json) but drop the image
        n += 1
    return n
