from sqlalchemy import Boolean, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin


class CollegeDay(Base, TimestampMixin):
    __tablename__ = "college_days"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    day_name: Mapped[str] = mapped_column(String(20), nullable=False)  # Monday ...
    order: Mapped[int] = mapped_column(Integer, default=1)
    is_working: Mapped[bool] = mapped_column(Boolean, default=True)

    college_id: Mapped[int] = mapped_column(ForeignKey("colleges.id", ondelete="CASCADE"), nullable=False)

    college = relationship("College", back_populates="college_days")

    __table_args__ = (UniqueConstraint("day_name", "college_id", name="uq_college_day_name_college"),)

    def __repr__(self) -> str:
        return f"<CollegeDay {self.day_name}>"