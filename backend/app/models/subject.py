from sqlalchemy import Boolean, ForeignKey, Integer, String, Table, Column, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin

class_subjects = Table(
    "class_subjects",
    Base.metadata,
    Column("class_id", ForeignKey("classes.id", ondelete="CASCADE"), primary_key=True),
    Column("subject_id", ForeignKey("subjects.id", ondelete="CASCADE"), primary_key=True),
)


class Subject(Base, TimestampMixin):
    __tablename__ = "subjects"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    code: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    weekly_periods: Mapped[int | None] = mapped_column(Integer, nullable=True, default=4)
    requires_lab: Mapped[bool] = mapped_column(Boolean, default=False)

    college_id: Mapped[int] = mapped_column(ForeignKey("colleges.id", ondelete="CASCADE"), nullable=False)
    college = relationship("College", back_populates="subjects")
    classes = relationship("CollegeClass", secondary=class_subjects, back_populates="subjects")
    teachers = relationship("Teacher", secondary="teacher_subjects", back_populates="subjects")

    __table_args__ = (UniqueConstraint("code", "college_id", name="uq_subject_code_college"),)

    def __repr__(self) -> str:
        return f"<Subject {self.name}>"
