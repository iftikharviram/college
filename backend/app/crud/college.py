from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.role import Role
from app.models.college import College
from app.models.user import User
from app.schemas.college import CollegeCreate, CollegeUpdate

# CollegeCreate carries these alongside the college rows themselves; they are
# pulled out before the College model is built.
ADMIN_FIELDS = ("admin_username", "admin_password", "admin_email", "admin_first_name", "admin_last_name")


def get_college(db: Session, college_id: int) -> College | None:
    return db.query(College).filter(College.id == college_id).first()


def get_college_by_code(db: Session, code: str) -> College | None:
    return db.query(College).filter(College.code == code).first()


def get_colleges(db: Session, skip: int = 0, limit: int = 100) -> list[College]:
    return db.query(College).offset(skip).limit(limit).all()


def get_college_admin(db: Session, college_id: int) -> User | None:
    """The college-admin login the superadmin created for this college."""
    return db.query(User).filter(User.college_id == college_id, User.is_college_admin.is_(True)).first()


def create_college_admin(
    db: Session,
    college: College,
    *,
    username: str,
    password: str,
    email: str | None = None,
    first_name: str | None = None,
    last_name: str | None = None,
) -> User:
    """Build the college-admin user (flushed, not committed) with the Admin role.

    The default email must be a *valid* address: `UserResponse.email` is an
    EmailStr, so a `.local` style domain would 500 every response that
    serialises this user (including /auth/me right after login).
    """
    role = db.query(Role).filter(Role.name == "Admin").first()
    user = User(
        email=email or f"{username}@{college.code.lower()}.edu",
        username=username,
        password_hash=hash_password(password),
        first_name=first_name or "College",
        last_name=last_name or "Admin",
        is_active=True,
        is_superuser=False,
        is_college_admin=True,
        role_id=role.id if role else None,
        college_id=college.id,
    )
    db.add(user)
    db.flush()
    return user


def create_college(db: Session, data: CollegeCreate) -> College:
    payload = data.model_dump()
    admin = {field: payload.pop(field) for field in ADMIN_FIELDS}
    college = College(**payload)
    db.add(college)
    db.flush()
    if admin["admin_username"] and admin["admin_password"]:
        create_college_admin(
            db,
            college,
            username=admin["admin_username"],
            password=admin["admin_password"],
            email=admin["admin_email"],
            first_name=admin["admin_first_name"],
            last_name=admin["admin_last_name"],
        )
    db.commit()
    db.refresh(college)
    return college


def update_college(db: Session, college: College, data: CollegeUpdate) -> College:
    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(college, field, value)
    db.commit()
    db.refresh(college)
    return college


def delete_college(db: Session, college: College) -> None:
    # This database's users.college_id FK is ON DELETE SET NULL (older schema,
    # the models say CASCADE), so the college-admin login would survive as an
    # orphaned account that can still sign in. Remove it explicitly first.
    (
        db.query(User)
        .filter(User.college_id == college.id, User.is_college_admin.is_(True))
        .delete(synchronize_session=False)
    )
    # Bulk-delete instead of db.delete(college): the ORM would otherwise try to
    # NULL out every student's NOT NULL college_id before the delete and the
    # whole thing rolls back with an IntegrityError. The database cascades
    # (students, teachers, families, ...) from here.
    db.query(College).filter(College.id == college.id).delete(synchronize_session=False)
    db.commit()
