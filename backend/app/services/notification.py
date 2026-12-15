from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Notification


def notify(
    db: Session,
    recipient_id: UUID,
    type_: str,
    message_key: str,
    entity_type: str,
    entity_id: UUID,
    deduplication_key: str,
) -> Notification:
    existing = db.scalar(
        select(Notification).where(
            Notification.recipient_id == recipient_id,
            Notification.deduplication_key == deduplication_key,
        )
    )
    if existing:
        return existing
    item = Notification(
        recipient_id=recipient_id,
        type=type_,
        message_key=message_key,
        entity_type=entity_type,
        entity_id=entity_id,
        deduplication_key=deduplication_key,
        created_at=datetime.now(UTC),
    )
    db.add(item)
    return item
