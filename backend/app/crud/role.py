from sqlalchemy.orm import Session

from app.models.permission import Permission
from app.models.rbac import RolePermissionOverride
from app.models.role import Role, user_roles
from app.models.user import User
from app.schemas.role import RoleCreate, RoleUpdate


def get_role(db: Session, role_id: int) -> Role | None:
    return db.query(Role).filter(Role.id == role_id).first()


def get_role_by_name(db: Session, name: str, college_id: int | None = None) -> Role | None:
    """Find a role by name, PREFERRING the built-in (system) role.

    Flows like college account creation ask for "Student"/"Teacher"/"Parent"
    by name: those must resolve to the platform's shared role even if some
    college happens to own a custom role with the same name.
    """
    query = db.query(Role).filter(Role.name == name)
    if college_id is not None:
        # A tenant's own custom role of that name wins for that tenant...
        own = query.filter(Role.college_id == college_id).first()
        if own is not None:
            return own
    # ...otherwise the system role is the canonical answer.
    system = query.filter(Role.college_id.is_(None)).first()
    if system is not None:
        return system
    return query.first()


def get_roles(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    college_id: int | None = None,
    include_system: bool = True,
) -> list[Role]:
    """Built-in roles plus the college's own custom roles (tenant scoping)."""
    query = db.query(Role)
    if college_id is None:
        # Platform view: everything.
        pass
    elif include_system:
        query = query.filter((Role.college_id.is_(None)) | (Role.college_id == college_id))
    else:
        query = query.filter(Role.college_id == college_id)
    return query.order_by(Role.college_id.isnot(None), Role.name).offset(skip).limit(limit).all()


def role_user_counts(db: Session, role_ids: list[int]) -> dict[int, int]:
    """How many logins hold each role (primary or extra role alike)."""
    if not role_ids:
        return {}
    from sqlalchemy import func, select

    counts: dict[int, int] = {}
    for role_id, count in (
        db.query(user_roles.c.role_id, func.count(user_roles.c.user_id))
        .filter(user_roles.c.role_id.in_(role_ids))
        .group_by(user_roles.c.role_id)
        .all()
    ):
        counts[role_id] = int(count)
    # Accounts whose primary role predates the user_roles backfill still count.
    mirrored = select(user_roles.c.user_id)
    for role_id, count in (
        db.query(User.role_id, func.count(User.id))
        .filter(User.role_id.in_(role_ids), ~User.id.in_(mirrored))
        .group_by(User.role_id)
        .all()
    ):
        counts[role_id] = counts.get(role_id, 0) + int(count)
    return {rid: counts.get(rid, 0) for rid in role_ids}


def create_role(db: Session, data: RoleCreate, college_id: int | None = None) -> Role:
    """Create a CUSTOM role owned by `college_id` (None = platform-level)."""
    role = Role(name=data.name, description=data.description, college_id=college_id)
    if data.permission_ids:
        permissions = db.query(Permission).filter(Permission.id.in_(data.permission_ids)).all()
        role.permissions = permissions
    db.add(role)
    db.commit()
    db.refresh(role)
    return role


def update_role(db: Session, role: Role, data: RoleUpdate) -> Role:
    update_data = data.model_dump(exclude_unset=True)
    if "permission_ids" in update_data:
        permission_ids = update_data.pop("permission_ids")
        if permission_ids is not None:
            permissions = db.query(Permission).filter(Permission.id.in_(permission_ids)).all()
            role.permissions = permissions
    for field, value in update_data.items():
        setattr(role, field, value)
    db.commit()
    db.refresh(role)
    return role


# --- per-college permission overrides (built-in roles) ------------------------


def get_override(db: Session, college_id: int, role_id: int) -> RolePermissionOverride | None:
    return (
        db.query(RolePermissionOverride)
        .filter(
            RolePermissionOverride.college_id == college_id,
            RolePermissionOverride.role_id == role_id,
        )
        .first()
    )


def effective_permission_ids(db: Session, college_id: int | None, role: Role) -> list[int]:
    """The permission ids this college actually sees for the role.

    Custom role  -> its own role_permissions rows.
    Built-in role -> the college's override row if present, else the global grant.
    """
    if college_id is not None and role.college_id is None:
        override = get_override(db, college_id, role.id)
        if override is not None:
            return list(override.permission_ids or [])
    return [p.id for p in role.permissions]


def save_override(db: Session, college_id: int, role: Role, permission_ids: list[int], actor_id: int) -> Role:
    """Persist this college's permission set for a built-in role.

    Writing the SAME set as the global grant simply clears the override row
    (no point keeping a copy that matches the default).
    """
    global_ids = {p.id for p in role.permissions}
    override = get_override(db, college_id, role.id)
    if set(permission_ids) == global_ids:
        if override is not None:
            db.delete(override)
    else:
        if override is None:
            override = RolePermissionOverride(college_id=college_id, role_id=role.id)
            db.add(override)
        override.permission_ids = list(permission_ids)
        override.updated_by = actor_id
    db.commit()
    return role


def is_role_overridden(db: Session, college_id: int | None, role: Role) -> bool:
    if college_id is None or role.college_id is not None:
        return False
    return get_override(db, college_id, role.id) is not None


def delete_role(db: Session, role: Role) -> None:
    # SQLAlchemy deletes the role_permissions / user_roles association rows
    # itself (the relationships are loaded), and the DB-level ON DELETE CASCADE
    # is the safety net for anything else (overrides, strays).
    db.delete(role)
    db.commit()
