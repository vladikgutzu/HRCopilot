from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.security import create_access_token, hash_secret, verify_password
from app.models import Session as UserSession
from app.models import User
from app.services.audit import record_audit


def authenticate(db: Session, email: str, password: str) -> User | None:
    user = db.scalar(select(User).where(User.email == email.lower()))
    if user is None or not user.active or not verify_password(password, user.password_hash):
        record_audit(
            db,
            action="auth.login_failed",
            entity_type="user",
            metadata={"email_hash": hash_secret(email.lower())},
        )
        db.commit()
        return None
    return user


def start_session(db: Session, user: User, settings: Settings) -> tuple[str, str]:
    token, token_id, csrf_token, expires_at = create_access_token(user.id, settings)
    db.add(
        UserSession(
            user_id=user.id,
            token_hash=hash_secret(token_id),
            csrf_hash=hash_secret(csrf_token),
            expires_at=expires_at,
            created_at=datetime.now(UTC),
        )
    )
    record_audit(
        db,
        actor_id=user.id,
        action="auth.login_succeeded",
        entity_type="user",
        entity_id=user.id,
    )
    db.commit()
    return token, csrf_token


def revoke_session(db: Session, session: UserSession, actor: User) -> None:
    if session.revoked_at is None:
        session.revoked_at = datetime.now(UTC)
        record_audit(
            db,
            actor_id=actor.id,
            action="auth.logout",
            entity_type="session",
            entity_id=session.id,
        )
        db.commit()
