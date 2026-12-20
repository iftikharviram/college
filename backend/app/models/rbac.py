"""Centralized RBAC + account-audit tables.

Kept apart from the business models: this is the machinery behind the
College Admin's Staff Management / Role Management screens.
"""
from sqlalchemy import JSON, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin


class RolePermissionOverride(Base, TimestampMixin):
    """One college's own permission set for a BUILT-IN role.

    Semantics (row exists -> the college's set replaces the global grant,
    including "no permissions at all" via an empty list):

        row present   -> this college uses `permission_ids` for that role
        no row        -> the global `role_permissions` grant applies

    This is how a College Admin customises e.g. the Teacher role *for his
    college only* - the platform's roles and every other tenant stay intact.
    Custom roles (roles.college_id set) need no override: their grants are
    written straight into `role_permissions`.
    """

    __tablename__ = "role_permission_overrides"

    college_id: Mapped[int] = mapped_column(
        ForeignKey("colleges.id", ondelete="CASCADE"), primary_key=True
    )
    role_id: Mapped[int] = mapped_column(ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True)
    permission_ids: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    updated_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    role = relationship("Role")

    def __repr__(self) -> str:
        return f"<RolePermissionOverride College:{self.college_id} Role:{self.role_id}>"


class AuditLog(Base, TimestampMixin):
    """Administrative trail: account creation, role / permission changes,
    password resets and deactivations - who did what, to whom, when."""

    __tablename__ = "audit_logs"
    __table_args__ = (Index("ix_audit_logs_college_created", "college_id", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    # NULL = platform-level action (no college involved).
    college_id: Mapped[int | None] = mapped_column(
        ForeignKey("colleges.id", ondelete="CASCADE"), nullable=True, index=True
    )
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    action: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    subject_type: Mapped[str | None] = mapped_column(String(40), nullable=True)
    subject_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    detail: Mapped[str | None] = mapped_column(Text, nullable=True)

    actor = relationship("User", foreign_keys=[actor_id])

    def __repr__(self) -> str:
        return f"<AuditLog {self.action} actor:{self.actor_id}>"


class LoginHistory(Base, TimestampMixin):
    """Every sign-in attempt (success and failure) for the Login History page."""

    __tablename__ = "login_history"
    __table_args__ = (Index("ix_login_history_created", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    college_id: Mapped[int | None] = mapped_column(ForeignKey("colleges.id", ondelete="CASCADE"), nullable=True)
    username: Mapped[str] = mapped_column(String(100), nullable=False)
    success: Mapped[bool] = mapped_column(nullable=False, default=False)
    ip: Mapped[str | None] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(255), nullable=True)

    user = relationship("User", foreign_keys=[user_id])

    def __repr__(self) -> str:
        return f"<LoginHistory {self.username} success:{self.success}>"
