from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.api.dependencies import AdminAuth, CsrfAuth, CurrentAuth, Db
from app.models import AuditLog, Notification
from app.schemas.governance import AuditRead, NotificationRead

router = APIRouter(tags=["governance"])


@router.get("/notifications", response_model=list[NotificationRead])
def notifications(auth: CurrentAuth, db: Db):
    return list(
        db.scalars(
            select(Notification)
            .where(Notification.recipient_id == auth.user.id)
            .order_by(Notification.created_at.desc())
        ).all()
    )


@router.post("/notifications/{notification_id}/read", response_model=NotificationRead)
def read_notification(notification_id: UUID, auth: CsrfAuth, db: Db):
    item = db.scalar(
        select(Notification)
        .where(Notification.id == notification_id, Notification.recipient_id == auth.user.id)
        .with_for_update()
    )
    if not item:
        raise HTTPException(404, "Notification not found")
    item.read_at = datetime.now(UTC)
    db.commit()
    db.refresh(item)
    return item


@router.get("/audit-logs", response_model=list[AuditRead])
def audit_logs(_admin: AdminAuth, db: Db):
    return list(db.scalars(select(AuditLog).order_by(AuditLog.timestamp.desc()).limit(200)).all())
