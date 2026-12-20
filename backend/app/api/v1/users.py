from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_permission
from app.core.permissions import assigned_roles, effective_permissions
from app.crud.user import (
    create_user,
    delete_user,
    get_user,
    get_user_by_email,
    get_user_by_username,
    reset_password,
    update_user,
)
from app.models.permission import Permission
from app.models.teacher import Teacher
from app.models.user import User
from app.schemas.permission import PermissionResponse
from app.schemas.role import RoleResponse
from app.schemas.user import (
    PasswordResetResponse,
    UserCreate,
    UserResponse,
    UserUpdate,
    UserWithCredentialsResponse,
)
from app.services.audit import record_audit
from app.services.college_accounts import generate_password

router = APIRouter(prefix="/users", tags=["Users"])


# --- response builder ---------------------------------------------------------
def build_user_response(db: Session, user: User) -> UserResponse:
    """Serialize a user with EVERYTHING the frontend needs: primary role,
    full role set, the union of effective permissions (college overrides
    applied) and the linked staff record."""
    roles = assigned_roles(user)
    perm_ids = effective_permissions(db, user)
    permissions = db.query(Permission).filter(Permission.codename.in_(perm_ids)).all()
    staff_row = None
    if user.college_id is not None:
        staff_row = (
            db.query(Teacher)
            .filter(Teacher.college_id == user.college_id, Teacher.user_id == user.id)
            .first()
        )
    return UserResponse(
        id=user.id,
        email=user.email,
        username=user.username,
        first_name=user.first_name,
        last_name=user.last_name,
        phone=user.phone,
        is_active=user.is_active,
        is_superuser=user.is_superuser,
        role_id=user.role_id,
        role=RoleResponse.model_validate(user.role) if user.role else None,
        roles=[RoleResponse.model_validate(r) for r in roles],
        permissions=[PermissionResponse.model_validate(p) for p in permissions],
        college_id=user.college_id,
        must_change_password=user.must_change_password,
        staff=(
            {
                "id": staff_row.id,
                "employee_id": staff_row.employee_id,
                "designation": staff_row.designation,
                "department_id": staff_row.department_id,
            }
            if staff_row is not None
            else None
        ),
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


def _check_roles_assignable(db: Session, role_ids: list[int], college_id: int | None, current_user: User) -> None:
    """Tenant + privilege rules for role assignment."""
    if not role_ids:
        return
    from app.models.role import Role

    roles = db.query(Role).filter(Role.id.in_(role_ids)).all()
    if len(roles) != len(set(role_ids)):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unknown role in role_ids")
    # A college admin hands out his own custom roles + the built-in ones, but
    # NEVER another tenant's custom roles.
    for role in roles:
        if role.college_id is not None and role.college_id != college_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")


@router.get("/", response_model=list[UserResponse])
def list_users(
    skip: int = 0,
    limit: int = 100,
    search: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("view_user")),
):
    college_id = current_user.college_id if not current_user.is_superuser else None
    query = db.query(User)
    if college_id is not None:
        query = query.filter(User.college_id == college_id)
    if search:
        needle = f"%{search.lower()}%"
        query = query.filter(
            func.lower(User.username).like(needle)
            | func.lower(User.email).like(needle)
            | (func.lower(User.first_name) + " " + func.lower(User.last_name)).like(needle)
        )
    users = query.order_by(User.username).offset(skip).limit(limit).all()
    return [build_user_response(db, u) for u in users]


@router.get("/{user_id}", response_model=UserResponse)
def read_user(
    user_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_permission("view_user"))
):
    user = get_user(db, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if not current_user.is_superuser and user.college_id != current_user.college_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    return build_user_response(db, user)


@router.post("/", response_model=UserWithCredentialsResponse, status_code=status.HTTP_201_CREATED)
def create_new_user(
    data: UserCreate, db: Session = Depends(get_db), current_user: User = Depends(require_permission("create_user"))
):
    # Every account belongs to a tenant. The frontend never sends college_id,
    # so default to the CREATOR's own college - that keeps a college admin's
    # accounts inside his tenant, while the platform superadmin (college_id
    # NULL) still mints platform-level accounts. An explicit college_id is
    # honoured (platform superadmin targeting another tenant) and a mismatch
    # for a college admin is refused below (Rule 2).
    college_id = data.college_id if data.college_id is not None else current_user.college_id
    # Rule 3: only a platform superadmin may mint a superuser account.
    if data.is_superuser and not current_user.is_superuser:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    # Rule 2: an admin creates accounts for his own college only (unless the
    # platform superadmin explicitly targets another tenant).
    if not current_user.is_superuser and data.college_id is not None and data.college_id != current_user.college_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    # Login usernames are global (the login box has no tenant context).
    if get_user_by_email(db, data.email):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")
    if get_user_by_username(db, data.username):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Username already taken")
    if data.create_staff_record and data.employee_id:
        from app.crud.teacher import get_teacher_by_employee_id

        existing = get_teacher_by_employee_id(db, data.employee_id, college_id or 0)
        # An employee row WITHOUT a live login (its account was deleted, so
        # user_id is NULL) is reusable: create_user re-links the new login to
        # that same person instead of refusing or duplicating the employee.
        if existing is not None and existing.user_id is not None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Employee ID already exists")
    role_ids = data.role_ids if data.role_ids is not None else ([data.role_id] if data.role_id else [])
    _check_roles_assignable(db, role_ids, college_id, current_user)
    if not data.password:
        data.password = generate_password()  # admin hit "Generate" - a fresh temp password
    if data.is_superuser and data.must_change_password is None:
        data.must_change_password = False
    if data.must_change_password is None:
        data.must_change_password = True  # generated passwords always force a change
    try:
        user = create_user(db, data, college_id=college_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    record_audit(
        db,
        action="user.create",
        actor_id=current_user.id,
        college_id=college_id,
        subject_type="user",
        subject_id=user.id,
        detail=f"Created account '{user.username}' roles={role_ids} staff_record={data.create_staff_record}",
    )
    response = build_user_response(db, user)
    return UserWithCredentialsResponse(**response.model_dump(), temporary_password=data.password)


@router.patch("/{user_id}", response_model=UserResponse)
def update_existing_user(
    user_id: int,
    data: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("update_user")),
):
    user = get_user(db, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if not current_user.is_superuser and user.college_id != current_user.college_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    college_id = current_user.college_id if not current_user.is_superuser else None
    if data.email and data.email != user.email and get_user_by_email(db, data.email):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")
    if data.role_ids is not None:
        _check_roles_assignable(db, data.role_ids, user.college_id, current_user)
    # Rule 8: deactivation must take effect immediately - the row check in
    # get_current_user kills the session on the very next request.
    changes = []
    if data.is_active is not None and data.is_active != user.is_active:
        changes.append("activated" if data.is_active else "deactivated")
    if data.role_ids is not None and data.role_ids != [r.id for r in user.assigned_roles]:
        changes.append(f"roles={data.role_ids}")
    try:
        updated = update_user(db, user, data)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    if changes:
        record_audit(
            db,
            action="user.deactivate" if changes == ["deactivated"] else "user.update",
            actor_id=current_user.id,
            college_id=user.college_id,
            subject_type="user",
            subject_id=user.id,
            detail=f"Account '{user.username}': {', '.join(changes)}",
        )
    return build_user_response(db, updated)


@router.post("/{user_id}/password", response_model=PasswordResetResponse)
def reset_user_password(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("update_user")),
):
    """Admin password reset: generates a NEW temporary password, returns it
    once, and forces the account to change it before doing anything else."""
    user = get_user(db, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if not current_user.is_superuser and user.college_id != current_user.college_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    new_password = generate_password()
    reset_password(db, user, new_password, must_change=True)
    record_audit(
        db,
        action="user.password_reset",
        actor_id=current_user.id,
        college_id=user.college_id,
        subject_type="user",
        subject_id=user.id,
        detail=f"Password reset for '{user.username}' (temporary password issued)",
    )
    return PasswordResetResponse(user_id=user.id, username=user.username, password=new_password)


@router.delete("/{user_id}", response_model=UserResponse)
def delete_existing_user(
    user_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_permission("delete_user"))
):
    user = get_user(db, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if user.id == current_user.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot delete yourself")
    if not current_user.is_superuser and user.college_id != current_user.college_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    detail = f"Deleted account '{user.username}'"
    college_id, username = user.college_id, user.username
    delete_user(db, user)
    record_audit(
        db,
        action="user.delete",
        actor_id=current_user.id,
        college_id=college_id,
        subject_type="user",
        subject_id=user_id,
        detail=detail,
    )
    return user
