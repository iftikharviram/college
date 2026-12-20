from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import effective_permissions
from app.core.security import decode_token
from app.models.user import User

security_scheme = HTTPBearer()

PASSWORD_CHANGE_DETAIL = "You must change your password before continuing"


def _load_current_user(
    credentials: HTTPAuthorizationCredentials,
    db: Session,
) -> User:
    token = credentials.credentials
    payload = decode_token(token)
    if payload is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")
    user_id: int | None = int(payload.get("sub")) if payload.get("sub") else None
    if user_id is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token payload")
    user = db.query(User).filter(User.id == user_id).first()
    if not user or not user.is_active:
        # Deactivation (and deletion) takes effect immediately: the row check
        # happens on every single request, so no session cleanup is needed.
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or inactive")
    # Suspension kills already-issued tokens too: the platform's kill switch
    # must take effect on the next request, not just at the next login.
    # Platform (college-less) accounts are never affected.
    if user.college_id is not None and user.college is not None and not user.college.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your college is suspended — contact the platform",
        )
    return user


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security_scheme),
    db: Session = Depends(get_db),
) -> User:
    user = _load_current_user(credentials, db)
    # Rule 7 of the account-management spec: a temporary password only opens
    # the password-change screen. Everything else stays locked until the flag
    # clears, which kills the value of a leaked welcome SMS.
    if user.must_change_password:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=PASSWORD_CHANGE_DETAIL)
    return user


def get_current_user_allow_pending(
    credentials: HTTPAuthorizationCredentials = Depends(security_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Same checks as `get_current_user`, minus the forced-password-change
    lock. Reserved for the two endpoints that must answer while an account
    still owes its first password change: GET /auth/me (so the frontend can
    show the change screen) and POST /auth/change-password (so it can clear
    it)."""
    return _load_current_user(credentials, db)


def forbid_student(current_user: User = Depends(get_current_user)) -> User:
    """Students are limited to their own records: profile, homework, leave,
    attendance, results, timetable and fees.

    Routers that belong to staff-only modules (dashboard, the per-user
    notification bell) mount this so a Student login gets a clean 403 instead
    of seeing records that are not theirs. Homework, leave and the college-wide
    notice board (/notices) do NOT use it - those endpoints do their own
    per-student scoping, and every role reads the notice board.
    """
    role_name = current_user.role.name if current_user.role else ""
    if not current_user.is_superuser and role_name == "Student":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "Students can only access their own profile, homework, leave, "
                "attendance, results, timetable and fees"
            ),
        )
    return current_user


def require_any_permission(*acceptable_permissions: str):
    """OR-variant of require_permission: one of the listed permissions is enough.

    Used where a role may reach an endpoint either because it owns the module
    (admin: view_employeesalary) or because it is allowed only its own copy of
    it (teacher: view_ownsalary). Empty credential sets still fail closed.
    """

    def permission_checker(
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> User:
        if current_user.is_superuser:
            return current_user
        user_permissions = effective_permissions(db, current_user)
        if not user_permissions.intersection(acceptable_permissions):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing permission: one of {', '.join(acceptable_permissions)}",
            )
        return current_user

    return permission_checker


def require_permission(*required_permissions: str):
    def permission_checker(
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> User:
        if current_user.is_superuser:
            return current_user
        # Union of all assigned roles, with this college's permission
        # overrides applied - see app/core/permissions.py.
        user_permissions = effective_permissions(db, current_user)
        for perm in required_permissions:
            if perm not in user_permissions:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Missing permission: {perm}",
                )
        return current_user

    return permission_checker
