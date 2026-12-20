from sqlalchemy import String, Table, Column, ForeignKey, Index, Text, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin

role_permissions = Table(
    "role_permissions",
    Base.metadata,
    Column("role_id", ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
    Column("permission_id", ForeignKey("permissions.id", ondelete="CASCADE"), primary_key=True),
)

# Multi-role support: one login may carry several roles (e.g. Teacher AND
# Exam Officer), while `users.role_id` keeps pointing at the PRIMARY role
# that decides which portal the account lands on.
user_roles = Table(
    "user_roles",
    Base.metadata,
    Column("user_id", ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    Column("role_id", ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
)


class Role(Base, TimestampMixin):
    __tablename__ = "roles"
    # A role name is unique in its own scope: the built-in roles (one row per
    # name, college_id IS NULL) and each college's custom roles separately -
    # so "Exam Officer" can exist in two colleges at once, but never twice in
    # the same one.
    __table_args__ = (
        Index(
            "uq_roles_system_name",
            "name",
            unique=True,
            postgresql_where=text("college_id IS NULL"),
        ),
        Index(
            "uq_roles_college_name",
            "name",
            "college_id",
            unique=True,
            postgresql_where=text("college_id IS NOT NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    # NULL  -> built-in role shipped with the platform (grants owned by the
    #          code, editable per college only through an override);
    # set   -> custom role created by that college's admin, visible to that
    #          college only.
    college_id: Mapped[int | None] = mapped_column(
        ForeignKey("colleges.id", ondelete="CASCADE"), nullable=True, index=True
    )

    users = relationship("User", back_populates="role")
    users_multi = relationship("User", secondary="user_roles", back_populates="assigned_roles")
    permissions = relationship("Permission", secondary=role_permissions, back_populates="roles", lazy="selectin")

    @property
    def is_system(self) -> bool:
        """Built-in platform role (as opposed to a college's custom role)."""
        return self.college_id is None

    def __repr__(self) -> str:
        return f"<Role {self.name}>"
