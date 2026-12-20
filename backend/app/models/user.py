from sqlalchemy import Boolean, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    username: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_superuser: Mapped[bool] = mapped_column(Boolean, default=False)
    # Set on the college-admin login the superadmin creates with a new college.
    is_college_admin: Mapped[bool] = mapped_column(Boolean, default=False)
    # Temporary-password flag: a freshly created staff account (or an account
    # whose password an admin just reset) must set a new password before it
    # may use any data endpoint.
    must_change_password: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # PRIMARY role: decides which portal the account lands on and is what the
    # role picker falls back to. The full set of assigned roles lives in the
    # user_roles table (a staff member may hold several).
    role_id: Mapped[int | None] = mapped_column(ForeignKey("roles.id", ondelete="SET NULL"), nullable=True)
    role = relationship("Role", back_populates="users", lazy="selectin")
    assigned_roles = relationship("Role", secondary="user_roles", back_populates="users_multi", lazy="selectin")

    college_id: Mapped[int | None] = mapped_column(ForeignKey("colleges.id", ondelete="CASCADE"), nullable=True)
    college = relationship("College", back_populates="users")

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()

    def __repr__(self) -> str:
        return f"<User {self.username}>"
