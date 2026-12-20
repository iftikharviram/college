from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_permission
from app.crud.role import (
    create_role,
    delete_role,
    effective_permission_ids,
    get_role,
    get_role_by_name,
    get_roles,
    is_role_overridden,
    role_user_counts,
    save_override,
    update_role,
)
from app.models.permission import Permission
from app.models.role import Role
from app.models.user import User
from app.schemas.role import RoleCreate, RolePermissionsUpdate, RoleResponse, RoleUpdate
from app.services.audit import record_audit

router = APIRouter(prefix="/roles", tags=["Roles"])


def build_role_response(db: Session, role: Role, college_id: int | None) -> RoleResponse:
    """A role as the current college sees it: effective permissions (its own
    override applied for built-in roles) + how many logins hold it."""
    perm_ids = set(effective_permission_ids(db, college_id, role))
    permissions = db.query(Permission).filter(Permission.id.in_(perm_ids)).all() if perm_ids else []
    counts = role_user_counts(db, [role.id])
    return RoleResponse(
        id=role.id,
        name=role.name,
        description=role.description,
        college_id=role.college_id,
        is_system=role.college_id is None,
        is_overridden=is_role_overridden(db, college_id, role),
        user_count=counts.get(role.id, 0),
        permissions=permissions,
        created_at=role.created_at,
        updated_at=role.updated_at,
    )


def _get_scoped_role(db: Session, role_id: int, current_user: User) -> Role:
    """Load a role the caller is allowed to SEE: built-in or own-college
    (the platform superadmin sees every tenant's roles)."""
    role = get_role(db, role_id)
    if not role:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Role not found")
    if not current_user.is_superuser and role.college_id is not None and role.college_id != current_user.college_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    return role


@router.get("/", response_model=list[RoleResponse])
def list_roles(
    skip: int = 0,
    limit: int = 200,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("view_role")),
):
    college_id = None if current_user.is_superuser else current_user.college_id
    roles = get_roles(db, skip=skip, limit=limit, college_id=college_id)
    return [build_role_response(db, r, college_id) for r in roles]


@router.get("/{role_id}", response_model=RoleResponse)
def read_role(
    role_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_permission("view_role"))
):
    role = _get_scoped_role(db, role_id, current_user)
    college_id = None if current_user.is_superuser else current_user.college_id
    return build_role_response(db, role, college_id)


@router.post("/", response_model=RoleResponse, status_code=status.HTTP_201_CREATED)
def create_new_role(
    data: RoleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("create_role")),
):
    """Create a CUSTOM role for the caller's college (platform superadmin may
    create platform-level roles with no college)."""
    college_id = None if current_user.is_superuser else current_user.college_id
    # Rule 3: a college admin may not mint platform (college-less) roles.
    if college_id is None and not current_user.is_superuser:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    existing = get_role_by_name(db, data.name, college_id=college_id)
    # Reserved names: a built-in role with this name already exists (customize
    # it per college instead), or this college already owns the name.
    if existing is not None and existing.college_id in (college_id, None):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Role name already exists")
    # Permission ids must exist (they are global rows).
    if data.permission_ids:
        found = db.query(Permission.id).filter(Permission.id.in_(data.permission_ids)).all()
        if len(found) != len(set(data.permission_ids)):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unknown permission id")
    role = create_role(db, data, college_id=college_id)
    record_audit(
        db,
        action="role.create",
        actor_id=current_user.id,
        college_id=college_id,
        subject_type="role",
        subject_id=role.id,
        detail=f"Created role '{role.name}' with {len(role.permissions)} permissions",
    )
    return build_role_response(db, role, college_id)


@router.patch("/{role_id}", response_model=RoleResponse)
def update_existing_role(
    role_id: int,
    data: RoleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("update_role")),
):
    role = _get_scoped_role(db, role_id, current_user)
    college_id = None if current_user.is_superuser else current_user.college_id
    # Built-in roles are read-only except through PUT /roles/{id}/permissions
    # (which writes a per-college override instead of touching the platform).
    if role.college_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Built-in roles cannot be edited; customize them per college via the permissions endpoint",
        )
    if data.permission_ids is not None:
        if data.permission_ids:
            found = db.query(Permission.id).filter(Permission.id.in_(data.permission_ids)).all()
            if len(found) != len(set(data.permission_ids)):
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unknown permission id")
    # Custom roles write their grants straight into role_permissions
    # (update_role pops permission_ids and swaps the relationship).
    update_role(db, role, data)
    record_audit(
        db,
        action="role.update",
        actor_id=current_user.id,
        college_id=college_id,
        subject_type="role",
        subject_id=role.id,
        detail=f"Updated role '{role.name}'",
    )
    return build_role_response(db, role, college_id)


@router.put("/{role_id}/permissions", response_model=RoleResponse)
def set_role_permissions(
    role_id: int,
    data: RolePermissionsUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("update_role")),
):
    """THE permission matrix endpoint.

    Custom role      -> writes role_permissions (its own grants).
    Built-in role    -> writes this college's role_permission_overrides row,
                        so the platform defaults and other tenants stay intact.
    """
    role = _get_scoped_role(db, role_id, current_user)
    college_id = None if current_user.is_superuser else current_user.college_id
    permission_ids = list(dict.fromkeys(data.permission_ids))
    if permission_ids:
        found = db.query(Permission.id).filter(Permission.id.in_(permission_ids)).all()
        if len(found) != len(permission_ids):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unknown permission id")

    if role.college_id is None:
        if college_id is None:
            # Platform superadmin editing a built-in role updates the GLOBAL grant.
            update_role(db, role, RoleUpdate(permission_ids=permission_ids))
        else:
            save_override(db, college_id, role, permission_ids, current_user.id)
    else:
        update_role(db, role, RoleUpdate(permission_ids=permission_ids))

    record_audit(
        db,
        action="role.permissions",
        actor_id=current_user.id,
        college_id=college_id,
        subject_type="role",
        subject_id=role.id,
        detail=f"Set {len(permission_ids)} permissions on role '{role.name}'",
    )
    return build_role_response(db, role, college_id)


@router.delete("/{role_id}", response_model=RoleResponse)
def delete_existing_role(
    role_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_permission("delete_role"))
):
    role = _get_scoped_role(db, role_id, current_user)
    college_id = None if current_user.is_superuser else current_user.college_id
    # Built-in roles are the platform's contract - never deletable.
    if role.college_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Built-in roles cannot be deleted",
        )
    counts = role_user_counts(db, [role.id])
    if counts.get(role.id, 0) > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Role is still assigned to users; reassign them first",
        )
    from app.models.rbac import RolePermissionOverride

    # Custom roles never carry overrides (only built-in roles do), but clear
    # any stray row so a re-created role starts clean.
    db.query(RolePermissionOverride).filter(RolePermissionOverride.role_id == role.id).delete(
        synchronize_session=False
    )
    db.commit()
    detail = f"Deleted role '{role.name}'"
    delete_role(db, role)
    record_audit(
        db,
        action="role.delete",
        actor_id=current_user.id,
        college_id=college_id,
        subject_type="role",
        subject_id=role_id,
        detail=detail,
    )
    return role
