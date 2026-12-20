from sqlalchemy import ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin


class Department(Base, TimestampMixin):
    """An academic department of a college (e.g. IT, Mathematics, English).

    Students belong to a department through their class (`classes.department_id`);
    teachers may be assigned directly (`teachers.department_id`). Deleting a
    department sets those links to NULL rather than deleting classes/teachers.
    """

    __tablename__ = "departments"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    code: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    college_id: Mapped[int] = mapped_column(ForeignKey("colleges.id", ondelete="CASCADE"), nullable=False)
    # use_alter breaks the departments<->teachers circular FK: teachers is
    # created first, then this FK is added via ALTER TABLE.
    head_teacher_id: Mapped[int | None] = mapped_column(
        ForeignKey("teachers.id", ondelete="SET NULL", use_alter=True, name="fk_departments_head_teacher"),
        nullable=True,
    )

    college = relationship("College", back_populates="departments")
    head_teacher = relationship("Teacher", foreign_keys=[head_teacher_id])
    classes = relationship("CollegeClass", back_populates="department")
    teachers = relationship("Teacher", back_populates="department", foreign_keys="[Teacher.department_id]")

    __table_args__ = (UniqueConstraint("code", "college_id", name="uq_department_code_college"),)

    def __repr__(self) -> str:
        return f"<Department {self.name}>"
