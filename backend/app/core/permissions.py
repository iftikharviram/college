"""Effective-permission resolution for the centralized RBAC module.

One login may hold SEVERAL roles (users.role_id = primary + user_roles), and a
college may have customised a built-in role's permission set for itself
(role_permission_overrides). Both are merged here so every portal - and the
backend guards - read a single, consistent answer.
"""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.permission import Permission
from app.models.rbac import RolePermissionOverride
from app.models.role import Role
from app.models.user import User


def assigned_roles(user: User) -> list[Role]:
    """Every role the user holds, PRIMARY role first.

    Falls back to the primary role alone for accounts whose user_roles rows
    are not backfilled yet (e.g. a DB seeded before this module existed).
    """
    roles = [r for r in (user.assigned_roles or []) if r is not None]
    if not roles:
        return [user.role] if user.role else []
    primary_id = user.role_id
    roles.sort(key=lambda r: 0 if r.id == primary_id else 1)
    return roles


def role_permission_map(db: Session, college_id: int | None, roles: list[Role]) -> dict[int, set[str]]:
    """Effective permission codenames per role id, override applied.

    A college's override row REPLACES the global grant for that role
    (including replacing it with the empty set), so an admin who strips a
    permission for his own college never touches the platform defaults or
    another tenant.
    """
    result: dict[int, set[str]] = {r.id: {p.codename for p in r.permissions} for r in roles}
    if college_id is None or not roles:
        return result
    overrides = (
        db.query(RolePermissionOverride)
        .filter(
            RolePermissionOverride.college_id == college_id,
            RolePermissionOverride.role_id.in_(list(result.keys())),
        )
        .all()
    )
    if not overrides:
        return result
    wanted = {pid for ov in overrides for pid in (ov.permission_ids or [])}
    names: dict[int, str] = {}
    if wanted:
        names = dict(db.query(Permission.id, Permission.codename).filter(Permission.id.in_(wanted)).all())
    for ov in overrides:
        result[ov.role_id] = {names[pid] for pid in (ov.permission_ids or []) if pid in names}
    return result


def effective_permissions(db: Session, user: User) -> set[str]:
    """The union of every assigned role's effective permissions."""
    if user.is_superuser:
        return {codename for (codename,) in db.query(Permission.codename).all()}
    roles = assigned_roles(user)
    return set().union(*role_permission_map(db, user.college_id, roles).values()) if roles else set()
