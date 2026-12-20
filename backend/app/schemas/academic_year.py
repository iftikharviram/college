from datetime import date, datetime

from pydantic import BaseModel


class AcademicYearBase(BaseModel):
    name: str
    start_date: date
    end_date: date
    is_current: bool = False


class AcademicYearCreate(AcademicYearBase):
    pass


class AcademicYearUpdate(BaseModel):
    name: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    is_current: bool | None = None


class AcademicYearResponse(AcademicYearBase):
    id: int
    college_id: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
