from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.role import Role
from app.models.teacher import Teacher
from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate


def get_user(db: Session, user_id: int) -> User | None:
    return db.query(User).filter(User.id == user_id).first()


def get_user_by_email(db: Session, email: str, college_id: int | None = None) -> User | None:
    query = db.query(User).filter(User.email == email)
    if college_id is not None:
        query = query.filter(User.college_id == college_id)
    return query.first()


def get_user_by_username(db: Session, username: str, college_id: int | None = None) -> User | None:
    query = db.query(User).filter(User.username == username)
    if college_id is not None:
        query = query.filter(User.college_id == college_id)
    return query.first()


def get_users(db: Session, skip: int = 0, limit: int = 100, college_id: int | None = None) -> list[User]:
    query = db.query(User)
    if college_id is not None:
        query = query.filter(User.college_id == college_id)
    return query.offset(skip).limit(limit).all()


def assignable_roles(db: Session, role_ids: list[int], college_id: int | None) -> list[Role]:
    """Roles a given college is allowed to hand out.

    Rules: the built-in roles (college_id IS NULL) are available to everyone;
    a custom role only to its own college. Anything else is rejected by the
    caller (this returns what matched, the caller compares counts).
    """
    if not role_ids:
        return []
    return (
        db.query(Role)
        .filter(Role.id.in_(role_ids))
        .filter((Role.college_id.is_(None)) | (Role.college_id == college_id))
        .all()
    )


def sync_user_roles(db: Session, user: User, role_ids: list[int]) -> None:
    """Replace the user's full role set. First entry becomes the primary role.

    `users.role_id` (primary, drives portal routing) is kept in lock-step with
    the `user_roles` rows so both stay a single source of truth.
    """
    ordered = list(dict.fromkeys(role_ids))  # de-dupe, keep order
    roles = assignable_roles(db, ordered, user.college_id)
    if len(roles) != len(ordered):
        raise ValueError("One or more roles are not assignable to this college")
    by_id = {r.id: r for r in roles}
    ordered_roles = [by_id[rid] for rid in ordered]
    user.assigned_roles = ordered_roles
    user.role_id = ordered_roles[0].id if ordered_roles else None


def create_user(db: Session, data: UserCreate, college_id: int | None = None) -> User:
    role_ids = data.role_ids if data.role_ids is not None else ([data.role_id] if data.role_id else [])
    user = User(
        email=data.email,
        username=data.username,
        password_hash=hash_password(data.password),
        first_name=data.first_name,
        last_name=data.last_name,
        phone=data.phone,
        is_active=data.is_active,
        is_superuser=data.is_superuser,
        college_id=college_id,
        must_change_password=bool(data.must_change_password),
    )
    # Set the roles after the user row exists (user_roles needs the PK).
    db.add(user)
    db.flush()
    if role_ids:
        sync_user_roles(db, user, role_ids)

    # Step 1 of the account workflow: the staff record (employee row) that the
    # login belongs to - created in the same transaction as the credentials.
    if data.create_staff_record:
        if not data.employee_id:
            raise ValueError("employee_id is required when create_staff_record is set")
        existing = (
            db.query(Teacher)
            .filter(Teacher.college_id == college_id, Teacher.employee_id == data.employee_id)
            .first()
        )
        if existing is not None:
            # The person is already in the staff directory but their login was
            # deleted (user_id NULL): re-attach the new login to the SAME
            # employee row - salary/attendance history stays intact and the
            # employee ID is free to be handed out again.
            existing.user_id = user.id
            existing.first_name = data.first_name
            existing.last_name = data.last_name
            existing.email = data.email
            existing.phone = data.phone or existing.phone
            if data.designation:
                existing.designation = data.designation
            if data.department_id is not None:
                existing.department_id = data.department_id
        else:
            teacher = Teacher(
                college_id=college_id,
                employee_id=data.employee_id,
                first_name=data.first_name,
                last_name=data.last_name,
                email=data.email,
                phone=data.phone,
                designation=data.designation,
                department_id=data.department_id,
                user_id=user.id,
            )
            db.add(teacher)

    db.commit()
    db.refresh(user)
    return user


def update_user(db: Session, user: User, data: UserUpdate) -> User:
    update_data = data.model_dump(exclude_unset=True)
    role_ids = update_data.pop("role_ids", None)
    # role_id alone (legacy callers) still updates the primary role only when
    # role_ids was not supplied; an explicit empty role_ids list clears all.
    if role_ids is None and "role_id" in update_data:
        primary = update_data.pop("role_id")
        if primary is not None:
            role_ids = [primary] + [r.id for r in user.assigned_roles if r.id != primary]
        else:
            role_ids = []
    for field, value in update_data.items():
        setattr(user, field, value)
    if role_ids is not None:
        sync_user_roles(db, user, role_ids)
    db.commit()
    db.refresh(user)
    return user


def reset_password(db: Session, user: User, new_password: str, *, must_change: bool = True) -> None:
    """Admin-initiated password reset: hash the new password and (by default)
    force the account to change it again on next use of a temporary password."""
    user.password_hash = hash_password(new_password)
    user.must_change_password = must_change
    db.commit()


def delete_user(db: Session, user: User) -> None:
    db.delete(user)
    db.commit()
