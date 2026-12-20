from sqlalchemy import ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin


class CollegeClass(Base, TimestampMixin):
    __tablename__ = "classes"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    code: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    academic_year_id: Mapped[int] = mapped_column(ForeignKey("academic_years.id", ondelete="CASCADE"), nullable=False)
    department_id: Mapped[int | None] = mapped_column(ForeignKey("departments.id", ondelete="SET NULL"), nullable=True)

    college_id: Mapped[int] = mapped_column(ForeignKey("colleges.id", ondelete="CASCADE"), nullable=False)
    college = relationship("College", back_populates="classes")
    academic_year = relationship("AcademicYear", back_populates="classes")
    department = relationship("Department", back_populates="classes")
    sections = relationship("Section", back_populates="college_class", cascade="all, delete-orphan")
    subjects = relationship("Subject", secondary="class_subjects", back_populates="classes")

    __table_args__ = (
        # A class code repeats every academic year ("Class 5" exists in 2025-2026
        # and again in 2026-2027), so uniqueness is scoped to the academic year.
        UniqueConstraint("code", "academic_year_id", name="uq_class_code_academic_year"),
    )

    def __repr__(self) -> str:
        return f"<CollegeClass {self.name}>"
