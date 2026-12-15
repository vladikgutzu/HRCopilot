from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class NotificationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    type: str
    message_key: str
    entity_type: str
    entity_id: UUID
    read_at: datetime | None
    created_at: datetime


class AuditRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    actor_id: UUID | None
    action: str
    entity_type: str
    entity_id: UUID | None
    safe_metadata: dict
    timestamp: datetime


class ConfirmAction(BaseModel):
    confirmed: bool
