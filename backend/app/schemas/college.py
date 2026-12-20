from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class CollegeBase(BaseModel):
    name: str
    code: str
    # 1-3 digit numeric campus/branch code: the first block of the fee-challan PSID
    campus_code: str | None = Field(default=None, pattern=r"^\d{1,3}$")
    address: str | None = None
    phone: str | None = None
    email: str | None = None
    logo_url: str | None = None
    show_fees_to_students: bool = True
    is_active: bool = True


class CollegeCreate(CollegeBase):
    # College-admin login created together with the college on the superadmin's
    # "Add College" form. Both or neither - an admin needs an ID *and* a password.
    admin_username: str | None = Field(default=None, min_length=3, max_length=100, pattern=r"^[A-Za-z0-9._-]+$")
    admin_password: str | None = Field(default=None, min_length=6, max_length=128)
    admin_email: EmailStr | None = None
    admin_first_name: str | None = None
    admin_last_name: str | None = None


class CollegeUpdate(BaseModel):
    name: str | None = None
    campus_code: str | None = Field(default=None, pattern=r"^\d{1,3}$")
    address: str | None = None
    phone: str | None = None
    email: str | None = None
    logo_url: str | None = None
    show_fees_to_students: bool | None = None
    # Registrar Portal: TRUE = the Principal/College Admin gives the final
    # yes on an admission, FALSE = the Registrar may approve directly.
    admission_requires_approval: bool | None = None
    is_active: bool | None = None


class CollegeAdminInfo(BaseModel):
    """The college-admin account belonging to a college (never exposes the hash)."""

    college_id: int
    id: int
    username: str
    email: str
    first_name: str
    last_name: str
    is_active: bool


class CollegeAdminCreate(BaseModel):
    username: str = Field(min_length=3, max_length=100, pattern=r"^[A-Za-z0-9._-]+$")
    password: str = Field(min_length=6, max_length=128)
    email: EmailStr | None = None
    first_name: str | None = None
    last_name: str | None = None


class CollegeAdminUpdate(BaseModel):
    """Superadmin actions on one college's admin login: reset the ID,
    reset the password, or deactivate/activate the account."""

    username: str | None = Field(default=None, min_length=3, max_length=100, pattern=r"^[A-Za-z0-9._-]+$")
    password: str | None = Field(default=None, min_length=6, max_length=128)
    is_active: bool | None = None


class CollegeResponse(CollegeBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
