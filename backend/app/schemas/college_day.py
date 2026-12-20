from datetime import datetime

from pydantic import BaseModel, ConfigDict


class CollegeDayBase(BaseModel):
    day_name: str
    order: int = 1
    is_working: bool = True


class CollegeDayCreate(CollegeDayBase):
    pass


class CollegeDayUpdate(BaseModel):
    day_name: str | None = None
    order: int | None = None
    is_working: bool | None = None


class CollegeDayResponse(CollegeDayBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    college_id: int
    created_at: datetime
    updated_at: datetime
