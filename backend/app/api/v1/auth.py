from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, get_current_user_allow_pending
from app.core.security import create_access_token, create_refresh_token, decode_token, hash_password, verify_password
from app.crud.user import get_user, get_user_by_email, get_user_by_username
from app.models.user import User
from app.schemas.auth import ChangePasswordRequest, LoginRequest, MessageResponse, RefreshTokenRequest, TokenResponse
from app.schemas.user import UserResponse
from app.services.audit import record_login
from app.api.v1.users import build_user_response

router = APIRouter(prefix="/auth", tags=["Authentication"])

SUSPENDED_DETAIL = "Your college is suspended — contact the platform"


def _require_college_active(user: User) -> None:
    """A suspended tenant's logins stop working, platform staff are exempt.

    `colleges.is_active` is the platform's kill switch (toggled from the
    Platform portal). College-scoped accounts are refused at login AND on
    every already-issued token (see `deps.get_current_user`), so suspension
    needs no session cleanup. The platform superadmin has no college and is
    never affected.
    """
    if user.college_id is None:
        return
    college = user.college
    if college is not None and not college.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=SUSPENDED_DETAIL)


@router.post("/login", response_model=TokenResponse)
def login(data: LoginRequest, request: Request, db: Session = Depends(get_db)):
    # One login box for every portal: username OR email both work.
    if "@" in data.username:
        user = get_user_by_email(db, data.username)
    else:
        user = get_user_by_username(db, username=data.username)

    def _fail(detail: str, code: int, user_id: int | None = None, college_id: int | None = None) -> None:
        record_login(
            db,
            username=data.username,
            success=False,
            user_id=user_id,
            college_id=college_id,
            request=request,
        )
        raise HTTPException(status_code=code, detail=detail)

    if not user or not verify_password(data.password, user.password_hash):
        # Known username + wrong password still records the tenant, so the
        # college admin sees failed attempts against HIS accounts (unknown
        # usernames land with college_id NULL = platform-visible only).
        _fail(
            "Invalid credentials",
            status.HTTP_401_UNAUTHORIZED,
            user.id if user else None,
            user.college_id if user else None,
        )
    if not user.is_active:
        # Rule 8: deactivation is immediate - refused here AND on every
        # already-issued token (deps checks is_active per request).
        _fail("Account is inactive", status.HTTP_403_FORBIDDEN, user.id, user.college_id)
    try:
        _require_college_active(user)
    except HTTPException:
        _fail(SUSPENDED_DETAIL, status.HTTP_403_FORBIDDEN, user.id, user.college_id)
    record_login(
        db,
        username=data.username,
        success=True,
        user_id=user.id,
        college_id=user.college_id,
        request=request,
    )
    access_token = create_access_token(data={"sub": str(user.id)})
    refresh_token = create_refresh_token(data={"sub": str(user.id)})
    return TokenResponse(access_token=access_token, refresh_token=refresh_token)


@router.post("/refresh", response_model=TokenResponse)
def refresh_token(data: RefreshTokenRequest, db: Session = Depends(get_db)):
    payload = decode_token(data.refresh_token)
    if payload is None or payload.get("type") != "refresh":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")
    user_id = int(payload.get("sub"))
    user = get_user(db, user_id)
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or inactive")
    _require_college_active(user)
    access_token = create_access_token(data={"sub": str(user.id)})
    new_refresh_token = create_refresh_token(data={"sub": str(user.id)})
    return TokenResponse(access_token=access_token, refresh_token=new_refresh_token)


@router.post("/change-password", response_model=MessageResponse)
def change_password(
    data: ChangePasswordRequest,
    current_user: User = Depends(get_current_user_allow_pending),
    db: Session = Depends(get_db),
):
    if not verify_password(data.old_password, current_user.password_hash):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Incorrect current password")
    current_user.password_hash = hash_password(data.new_password)
    # The temporary-password lock lifts the moment the account picks its own
    # password - this is the ONLY endpoint (besides /auth/me) that may run
    # while must_change_password is still set.
    current_user.must_change_password = False
    db.commit()
    return MessageResponse(message="Password changed successfully")


@router.get("/me", response_model=UserResponse)
def get_me(
    current_user: User = Depends(get_current_user_allow_pending),
    db: Session = Depends(get_db),
):
    """Who am I: primary + all assigned roles, the UNION of effective
    permissions (college overrides applied) and the forced-change flag.

    Uses the pending-friendly dependency so a fresh temporary-password login
    can still learn it MUST change its password (everything else 403s).
    """
    return build_user_response(db, current_user)
