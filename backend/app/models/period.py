from datetime import time

from sqlalchemy import Boolean, ForeignKey, Integer, String, Time, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin


class Period(Base, TimestampMixin):
    __tablename__ = "periods"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(30), nullable=False)  # Period 1, Break ...
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
    order: Mapped[int] = mapped_column(Integer, default=1)
    is_break: Mapped[bool] = mapped_column(Boolean, default=False)

    college_id: Mapped[int] = mapped_column(ForeignKey("colleges.id", ondelete="CASCADE"), nullable=False)

    college = relationship("College", back_populates="periods")

    __table_args__ = (UniqueConstraint("name", "college_id", name="uq_period_name_college"),)

    def __repr__(self) -> str:
        return f"<Period {self.name}>"