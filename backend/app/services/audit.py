"""Audit trail + login history writers for the centralized user management.

Every account / role / permission administrative action goes through
`record_audit`, and every sign-in attempt through `record_login`, so the
College Admin's Audit Logs and Login History pages always have data.

Both writers are deliberately fire-and-forget-ish: they commit on their own
and never raise into the caller's request flow (a broken audit row must not
roll back the action it is describing).
"""
from __future__ import annotations

from fastapi import Request
from sqlalchemy.orm import Session

from app.models.rbac import AuditLog, LoginHistory


def record_audit(
    db: Session,
    *,
    action: str,
    actor_id: int | None,
    college_id: int | None,
    subject_type: str | None = None,
    subject_id: int | None = None,
    detail: str | None = None,
) -> None:
    """Write one administrative action. Commits immediately."""
    try:
        db.add(
            AuditLog(
                college_id=college_id,
                actor_id=actor_id,
                action=action,
                subject_type=subject_type,
                subject_id=subject_id,
                detail=detail,
            )
        )
        db.commit()
    except Exception:  # noqa: BLE001 - audit must never break the action
        db.rollback()


def record_login(
    db: Session,
    *,
    username: str,
    success: bool,
    user_id: int | None = None,
    college_id: int | None = None,
    request: Request | None = None,
) -> None:
    """Write one sign-in attempt (success or failure). Commits immediately."""
    ip: str | None = None
    user_agent: str | None = None
    if request is not None:
        if request.client is not None:
            ip = request.client.host
        ua = request.headers.get("user-agent")
        if ua:
            user_agent = ua[:255]
    try:
        db.add(
            LoginHistory(
                user_id=user_id,
                college_id=college_id,
                username=username,
                success=success,
                ip=ip,
                user_agent=user_agent,
            )
        )
        db.commit()
    except Exception:  # noqa: BLE001 - history must never break the login
        db.rollback()
