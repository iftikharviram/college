from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class AuditLogResponse(BaseModel):
    id: int
    college_id: int | None = None
    actor_id: int | None = None
    actor_name: str | None = None
    action: str
    subject_type: str | None = None
    subject_id: int | None = None
    detail: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class LoginHistoryResponse(BaseModel):
    id: int
    user_id: int | None = None
    college_id: int | None = None
    username: str
    success: bool
    ip: str | None = None
    user_agent: str | None = None
    user_full_name: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}
