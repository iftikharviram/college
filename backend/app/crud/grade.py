from sqlalchemy.orm import Session

from app.models.grade import Grade
from app.schemas.grade import GradeCreate, GradeUpdate


def get_grade(db: Session, grade_id: int) -> Grade | None:
    return db.query(Grade).filter(Grade.id == grade_id).first()


def get_grades(db: Session, college_id: int | None = None) -> list[Grade]:
    query = db.query(Grade)
    if college_id is not None:
        query = query.filter(Grade.college_id == college_id)
    return query.order_by(Grade.min_percentage.desc()).all()


def create_grade(db: Session, data: GradeCreate, college_id: int) -> Grade:
    grade = Grade(**data.model_dump(), college_id=college_id)
    db.add(grade)
    db.commit()
    db.refresh(grade)
    return grade


def update_grade(db: Session, grade: Grade, data: GradeUpdate) -> Grade:
    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(grade, field, value)
    db.commit()
    db.refresh(grade)
    return grade


def delete_grade(db: Session, grade: Grade) -> None:
    db.delete(grade)
    db.commit()


def get_grade_for_percentage(db: Session, percentage: float, college_id: int) -> Grade | None:
    return db.query(Grade).filter(
        Grade.college_id == college_id,
        Grade.min_percentage <= percentage,
        Grade.max_percentage >= percentage,
    ).first()
