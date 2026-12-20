from datetime import date

from sqlalchemy import Date, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin


class Homework(Base, TimestampMixin):
    __tablename__ = "homeworks"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    assigned_date: Mapped[date] = mapped_column(Date, nullable=False, default=date.today)
    due_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="active")

    academic_year_id: Mapped[int] = mapped_column(ForeignKey("academic_years.id", ondelete="CASCADE"), nullable=False)
    college_id: Mapped[int] = mapped_column(ForeignKey("colleges.id", ondelete="CASCADE"), nullable=False)
    teacher_id: Mapped[int] = mapped_column(ForeignKey("teachers.id", ondelete="CASCADE"), nullable=False)
    class_id: Mapped[int] = mapped_column(ForeignKey("classes.id", ondelete="CASCADE"), nullable=False)
    section_id: Mapped[int] = mapped_column(ForeignKey("sections.id", ondelete="CASCADE"), nullable=False)
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False)

    academic_year = relationship("AcademicYear")
    college = relationship("College")
    teacher = relationship("Teacher")
    college_class = relationship("CollegeClass")
    section = relationship("Section")
    subject = relationship("Subject")
    attachments = relationship(
        "HomeworkAttachment", back_populates="homework",
        cascade="all, delete-orphan", order_by="HomeworkAttachment.id",
    )
    submissions = relationship(
        "HomeworkSubmission", back_populates="homework",
        cascade="all, delete-orphan", order_by="HomeworkSubmission.id",
    )

    def __repr__(self) -> str:
        return f"<Homework {self.title}>"