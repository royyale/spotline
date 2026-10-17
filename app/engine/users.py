from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import User
from app.security import get_crypto


def find_user(db: Session, phone_e164: str) -> User | None:
    h = get_crypto().hash(phone_e164)
    return db.scalar(select(User).where(User.phone_hash == h, User.deleted_at.is_(None)))


def create_user(db: Session, phone_e164: str, now: datetime) -> User:
    c = get_crypto()
    user = User(
        phone_encrypted=c.encrypt(phone_e164),
        phone_hash=c.hash(phone_e164),
        conversation_state="new",
        conversation_data={},
        created_at=now,
    )
    db.add(user)
    db.flush()
    return user


def set_state(user: User, state: str, **data) -> None:
    """Replace state and merge data. Always assigns a new dict so SQLAlchemy sees the change."""
    user.conversation_state = state
    user.conversation_data = {**(user.conversation_data or {}), **data}


def clear_state_data(user: User, state: str) -> None:
    user.conversation_state = state
    user.conversation_data = {}
