from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin


class ClassAnnouncement(Base, TimestampMixin):
    """A message a teacher sends to one class/section (parents + students).

    Distinct from the college-wide notice board (/notices), which only the
    college admin writes; a teacher may only post to sections they teach.
    """

    __tablename__ = "class_announcements"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    college_id: Mapped[int] = mapped_column(ForeignKey("colleges.id", ondelete="CASCADE"), nullable=False, index=True)
    class_id: Mapped[int] = mapped_column(ForeignKey("classes.id", ondelete="CASCADE"), nullable=False)
    section_id: Mapped[int] = mapped_column(ForeignKey("sections.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id: Mapped[int | None] = mapped_column(ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True)
    teacher_id: Mapped[int | None] = mapped_column(ForeignKey("teachers.id", ondelete="SET NULL"), nullable=True)
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    title: Mapped[str] = mapped_column(String(200), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    # Who in the class should see it: students, parents or both.
    audience: Mapped[str] = mapped_column(String(20), nullable=False, default="both")

    college = relationship("College")
    college_class = relationship("CollegeClass")
    section = relationship("Section")
    subject = relationship("Subject")
    teacher = relationship("Teacher")
    created_by_user = relationship("User")

    def __repr__(self) -> str:
        return f"<ClassAnnouncement {self.title}>"
