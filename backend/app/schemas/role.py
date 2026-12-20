from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class RoleBase(BaseModel):
    name: str
    description: str | None = None


class RoleCreate(RoleBase):
    permission_ids: list[int] = []


class RoleUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    permission_ids: list[int] | None = None


class RolePermissionsUpdate(BaseModel):
    """The permission matrix a College Admin saves for a role.

    For a custom role this writes `role_permissions`; for a built-in role it
    writes this college's `role_permission_overrides` row, so only the
    saving college is affected.
    """

    permission_ids: list[int]


class RoleResponse(RoleBase):
    id: int
    # NULL = built-in platform role; set = custom role of that college.
    college_id: int | None = None
    is_system: bool = False
    # A built-in role whose grants this college has customised (or False for
    # custom roles - their grants are their own).
    is_overridden: bool = False
    # How many logins currently hold this role (primary or extra).
    user_count: int = 0
    created_at: datetime
    updated_at: datetime
    permissions: list[PermissionResponse] = []

    model_config = {"from_attributes": True}


from app.schemas.permission import PermissionResponse

PermissionResponse.model_rebuild()
RoleResponse.model_rebuild()
