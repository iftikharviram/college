from sqlalchemy.orm import Session

from app.models.college_day import CollegeDay
from app.schemas.college_day import CollegeDayCreate, CollegeDayUpdate


def get_college_day(db: Session, day_id: int) -> CollegeDay | None:
    return db.query(CollegeDay).filter(CollegeDay.id == day_id).first()


def get_college_day_by_name(db: Session, day_name: str, college_id: int) -> CollegeDay | None:
    return db.query(CollegeDay).filter(CollegeDay.day_name == day_name, CollegeDay.college_id == college_id).first()


def get_college_days(db: Session, college_id: int | None = None) -> list[CollegeDay]:
    query = db.query(CollegeDay)
    if college_id is not None:
        query = query.filter(CollegeDay.college_id == college_id)
    return query.order_by(CollegeDay.order, CollegeDay.day_name).all()


def get_working_college_days(db: Session, college_id: int) -> list[CollegeDay]:
    return (
        db.query(CollegeDay)
        .filter(CollegeDay.college_id == college_id, CollegeDay.is_working.is_(True))
        .order_by(CollegeDay.order)
        .all()
    )


def create_college_day(db: Session, data: CollegeDayCreate, college_id: int) -> CollegeDay:
    college_day = CollegeDay(**data.model_dump(), college_id=college_id)
    db.add(college_day)
    db.commit()
    db.refresh(college_day)
    return college_day


def update_college_day(db: Session, college_day: CollegeDay, data: CollegeDayUpdate) -> CollegeDay:
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(college_day, field, value)
    db.commit()
    db.refresh(college_day)
    return college_day


def delete_college_day(db: Session, college_day: CollegeDay) -> None:
    db.delete(college_day)
    db.commit()
