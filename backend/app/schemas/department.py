from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class DepartmentBase(BaseModel):
    name: str
    code: str
    description: str | None = None
    head_teacher_id: int | None = None


class DepartmentCreate(DepartmentBase):
    pass


class DepartmentUpdate(BaseModel):
    name: str | None = None
    code: str | None = None
    description: str | None = None
    head_teacher_id: int | None = None


class DepartmentResponse(DepartmentBase):
    id: int
    college_id: int
    head_teacher_name: str | None = None
    class_count: int = 0
    teacher_count: int = 0
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
