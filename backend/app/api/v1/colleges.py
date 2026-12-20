import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_current_user, require_permission
from app.core.security import hash_password
from app.crud.college import (
    create_college,
    create_college_admin,
    delete_college,
    get_college,
    get_college_admin,
    get_college_by_code,
    get_colleges,
    update_college,
)
from app.crud.user import get_user_by_email, get_user_by_username
from app.models.user import User
from app.schemas.college import (
    CollegeAdminCreate,
    CollegeAdminInfo,
    CollegeAdminUpdate,
    CollegeCreate,
    CollegeResponse,
    CollegeUpdate,
)
from app.schemas.user import UserResponse

router = APIRouter(prefix="/colleges", tags=["Colleges"])

ALLOWED_LOGO_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp"}
MAX_LOGO_SIZE_MB = 5


def _require_platform_admin(current_user: User) -> None:
    """The Colleges module belongs to the platform (college-less) superadmin.

    A college-scoped superuser (is_superuser but attached to a college) is that
    college's own admin: full power inside his college, but he must never see or
    manage the college registry or another college's admin credentials. The same
    rule drives the sidebar, so UI and API always agree.
    """
    if not (current_user.is_superuser and current_user.college_id is None):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the platform superadmin can manage colleges",
        )


def _find_college_admin(db: Session, college_id: int) -> User:
    college = get_college(db, college_id)
    if not college:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="College not found")
    admin = get_college_admin(db, college_id)
    if not admin:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="This college has no admin account")
    return admin


@router.get("/", response_model=list[CollegeResponse])
def list_colleges(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("view_college")),
):
    _require_platform_admin(current_user)
    return get_colleges(db, skip=skip, limit=limit)


@router.get("/admins", response_model=list[CollegeAdminInfo])
def list_college_admins(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Every college-admin login, so the superadmin can reset/deactivate them."""
    _require_platform_admin(current_user)
    admins = db.query(User).filter(User.is_college_admin.is_(True), User.college_id.is_not(None)).all()
    return [
        CollegeAdminInfo(
            college_id=user.college_id,
            id=user.id,
            username=user.username,
            email=user.email,
            first_name=user.first_name,
            last_name=user.last_name,
            is_active=user.is_active,
        )
        for user in admins
    ]


@router.get("/{college_id}", response_model=CollegeResponse)
def read_college(
    college_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_permission("view_college"))
):
    _require_platform_admin(current_user)
    college = get_college(db, college_id)
    if not college:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="College not found")
    return college


@router.post("/", response_model=CollegeResponse, status_code=status.HTTP_201_CREATED)
def create_new_college(
    data: CollegeCreate, db: Session = Depends(get_db), current_user: User = Depends(require_permission("create_college"))
):
    _require_platform_admin(current_user)
    if bool(data.admin_username) != bool(data.admin_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="College admin ID and password must both be provided",
        )
    if data.admin_username and get_user_by_username(db, data.admin_username):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="College admin ID already taken")
    if data.admin_email and get_user_by_email(db, data.admin_email):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")
    return create_college(db, data)


@router.patch("/{college_id}", response_model=CollegeResponse)
def update_existing_college(
    college_id: int,
    data: CollegeUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("update_college")),
):
    _require_platform_admin(current_user)
    college = get_college(db, college_id)
    if not college:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="College not found")
    return update_college(db, college, data)


@router.post("/{college_id}/logo", response_model=CollegeResponse)
async def upload_college_logo(
    college_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("update_college")),
):
    _require_platform_admin(current_user)
    college = get_college(db, college_id)
    if not college:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="College not found")

    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_LOGO_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Only JPG, PNG, GIF or WebP images are allowed"
        )
    content = await file.read()
    if len(content) > MAX_LOGO_SIZE_MB * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=f"Logo must be smaller than {MAX_LOGO_SIZE_MB}MB"
        )
    if not content:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Empty file")

    upload_dir = Path(settings.UPLOAD_DIR) / "logos"
    upload_dir.mkdir(parents=True, exist_ok=True)
    filename = f"college_{college.id}_{uuid.uuid4().hex}{suffix}"
    (upload_dir / filename).write_bytes(content)

    if college.logo_url and college.logo_url.startswith("/uploads/logos/"):
        old = Path(settings.UPLOAD_DIR) / "logos" / Path(college.logo_url).name
        if old.is_file():
            try:
                old.unlink()
            except OSError:
                pass

    college.logo_url = f"/uploads/logos/{filename}"
    db.commit()
    db.refresh(college)
    return college


@router.post("/{college_id}/admin", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_college_admin_account(
    college_id: int,
    data: CollegeAdminCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Give a college that was created without one an admin ID + password."""
    _require_platform_admin(current_user)
    college = get_college(db, college_id)
    if not college:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="College not found")
    if get_college_admin(db, college_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="This college already has an admin account")
    if get_user_by_username(db, data.username):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="College admin ID already taken")
    email = data.email or f"{data.username}@{college.code.lower()}.edu"
    if get_user_by_email(db, email):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")
    admin = create_college_admin(
        db,
        college,
        username=data.username,
        password=data.password,
        email=data.email,
        first_name=data.first_name,
        last_name=data.last_name,
    )
    db.commit()
    db.refresh(admin)
    return admin


@router.patch("/{college_id}/admin", response_model=UserResponse)
def update_college_admin_account(
    college_id: int,
    data: CollegeAdminUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Superadmin resets a college admin's ID or password, or deactivates/activates it."""
    _require_platform_admin(current_user)
    if data.username is None and data.password is None and data.is_active is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide a new ID, a new password or an active status",
        )
    admin = _find_college_admin(db, college_id)
    if data.username and data.username != admin.username:
        existing = get_user_by_username(db, data.username)
        if existing and existing.id != admin.id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="College admin ID already taken")
        admin.username = data.username
    if data.password:
        admin.password_hash = hash_password(data.password)
    if data.is_active is not None:
        admin.is_active = data.is_active
    db.commit()
    db.refresh(admin)
    return admin


@router.delete("/{college_id}", response_model=CollegeResponse)
def delete_existing_college(
    college_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_permission("delete_college"))
):
    _require_platform_admin(current_user)
    college = get_college(db, college_id)
    if not college:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="College not found")
    # Snapshot before the delete: after commit the row is gone, and touching
    # the expired ORM object again would raise ObjectDeletedError.
    snapshot = CollegeResponse.model_validate(college)
    delete_college(db, college)
    return snapshot
