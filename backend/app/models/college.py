from sqlalchemy import Boolean, Float, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin


class College(Base, TimestampMixin):
    __tablename__ = "colleges"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    # 3-digit numeric campus/branch code used as the PSID block for bank fee challans
    campus_code: Mapped[str | None] = mapped_column(String(3), nullable=True, unique=True, index=True)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    logo_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    # Student portal: students always see their own fees unless a college opts out.
    show_fees_to_students: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    # Accountant Portal approval thresholds (College Admin configures these).
    # An expense at/above the threshold that is not entered by an approver is
    # held as `pending` until a principal/admin approves it.
    expense_approval_threshold: Mapped[float] = mapped_column(Float, default=10000.0, nullable=False)
    concession_approval_threshold: Mapped[float] = mapped_column(Float, default=5000.0, nullable=False)
    payroll_requires_approval: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    # Registrar Portal: when TRUE the Registrar's approval only moves an
    # application to `approved`-pending - the Principal/Admin must approve.
    admission_requires_approval: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    users = relationship("User", back_populates="college")
    academic_years = relationship("AcademicYear", back_populates="college")
    classes = relationship("CollegeClass", back_populates="college")
    departments = relationship("Department", back_populates="college", cascade="all, delete-orphan")
    sections = relationship("Section", back_populates="college")
    subjects = relationship("Subject", back_populates="college")
    students = relationship("Student", back_populates="college")
    parents = relationship("Parent", back_populates="college")
    teachers = relationship("Teacher", back_populates="college")
    fee_heads = relationship("FeeHead", back_populates="college", cascade="all, delete-orphan")
    fee_groups = relationship("FeeGroup", back_populates="college", cascade="all, delete-orphan")
    board_fee_schedules = relationship("BoardFeeSchedule", back_populates="college", cascade="all, delete-orphan")
    rooms = relationship("Room", back_populates="college", cascade="all, delete-orphan")
    college_days = relationship("CollegeDay", back_populates="college", cascade="all, delete-orphan")
    periods = relationship("Period", back_populates="college", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<College {self.code}>"
