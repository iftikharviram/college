from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_permission
from app.models.rbac import AuditLog, LoginHistory
from app.models.user import User
from app.schemas.rbac import AuditLogResponse, LoginHistoryResponse

router = APIRouter(tags=["Audit"])


@router.get("/audit-logs/", response_model=list[AuditLogResponse])
def list_audit_logs(
    skip: int = 0,
    limit: int = 100,
    action: str | None = None,
    college_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("view_auditlog")),
):
    """Administrative trail (account / role / permission changes).

    A college admin sees his own college's rows; the platform superadmin may
    pass ?college_id= to inspect one tenant (or none for platform actions).
    """
    query = db.query(AuditLog)
    if current_user.is_superuser:
        if college_id is not None:
            query = query.filter(AuditLog.college_id == college_id)
    else:
        query = query.filter(AuditLog.college_id == current_user.college_id)
    if action:
        query = query.filter(AuditLog.action == action)
    logs = query.order_by(AuditLog.created_at.desc()).offset(skip).limit(limit).all()
    return [_serialize(log) for log in logs]


@router.get("/login-history/", response_model=list[LoginHistoryResponse])
def list_login_history(
    skip: int = 0,
    limit: int = 100,
    success: bool | None = None,
    username: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("view_loginhistory")),
):
    """Every sign-in attempt for this college (or all, for the platform)."""
    query = db.query(LoginHistory)
    if not current_user.is_superuser:
        query = query.filter(LoginHistory.college_id == current_user.college_id)
    if success is not None:
        query = query.filter(LoginHistory.success == success)
    if username:
        query = query.filter(LoginHistory.username.ilike(f"%{username}%"))
    rows = query.order_by(LoginHistory.created_at.desc()).offset(skip).limit(limit).all()
    return [
        LoginHistoryResponse(
            id=r.id,
            user_id=r.user_id,
            college_id=r.college_id,
            username=r.username,
            success=r.success,
            ip=r.ip,
            user_agent=r.user_agent,
            created_at=r.created_at,
            user_full_name=(f"{r.user.first_name} {r.user.last_name}" if r.user is not None else None),
        )
        for r in rows
    ]


def _serialize(log: AuditLog) -> AuditLogResponse:
    return AuditLogResponse(
        id=log.id,
        college_id=log.college_id,
        actor_id=log.actor_id,
        actor_name=(f"{log.actor.first_name} {log.actor.last_name}" if log.actor is not None else None),
        action=log.action,
        subject_type=log.subject_type,
        subject_id=log.subject_id,
        detail=log.detail,
        created_at=log.created_at,
    )
