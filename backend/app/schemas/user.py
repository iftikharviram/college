from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, EmailStr


class UserBase(BaseModel):
    email: EmailStr
    username: str
    first_name: str
    last_name: str
    phone: str | None = None


class StaffLink(BaseModel):
    """The staff record this login is attached to (Employees module).

    Login credentials and staff information live in separate tables on
    purpose - a user row is authentication only; the person's job data sits
    on the teacher/employee row.
    """

    id: int
    employee_id: str
    designation: str | None = None
    department_id: int | None = None


class UserCreate(UserBase):
    password: str
    # PRIMARY role (kept for backwards compatibility). Prefer `role_ids`,
    # whose FIRST entry becomes the primary role.
    role_id: int | None = None
    # Full role set for multi-role staff (Teacher + Exam Officer, ...).
    role_ids: list[int] | None = None
    college_id: int | None = None
    is_active: bool = True
    is_superuser: bool = False
    # A generated/temporary password must be replaced before first use.
    must_change_password: bool | None = None
    # Optional: create the staff record (teacher/employee row) together with
    # the login, so one form does steps 1+2 of the account workflow.
    create_staff_record: bool = False
    employee_id: str | None = None
    designation: str | None = None
    department_id: int | None = None


class UserUpdate(BaseModel):
    email: EmailStr | None = None
    first_name: str | None = None
    last_name: str | None = None
    phone: str | None = None
    is_active: bool | None = None
    role_id: int | None = None
    role_ids: list[int] | None = None
    must_change_password: bool | None = None


class UserResponse(UserBase):
    id: int
    is_active: bool
    is_superuser: bool
    role_id: int | None = None
    role: RoleResponse | None = None
    # Every assigned role (primary first) - powers the portal role picker.
    roles: list[RoleResponse] = []
    # Union of all assigned roles' effective permissions (overrides applied).
    permissions: list[PermissionResponse] = []
    college_id: int | None = None
    must_change_password: bool = False
    staff: StaffLink | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class UserWithCredentialsResponse(UserResponse):
    """Returned ONCE, only from account creation / password reset: the plain
    password is handed over here and never stored or shown again."""

    temporary_password: str | None = None


class PasswordResetResponse(BaseModel):
    user_id: int
    username: str
    password: str


from app.schemas.permission import PermissionResponse
from app.schemas.role import RoleResponse

RoleResponse.model_rebuild()
PermissionResponse.model_rebuild()
UserResponse.model_rebuild()
UserWithCredentialsResponse.model_rebuild()
