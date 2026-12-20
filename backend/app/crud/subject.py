from sqlalchemy.orm import Session

from app.models.subject import Subject
from app.schemas.subject import SubjectCreate, SubjectUpdate


def get_subject(db: Session, subject_id: int) -> Subject | None:
    return db.query(Subject).filter(Subject.id == subject_id).first()


def get_subject_by_code(db: Session, code: str, college_id: int) -> Subject | None:
    return db.query(Subject).filter(Subject.code == code, Subject.college_id == college_id).first()


def get_subjects(db: Session, skip: int = 0, limit: int = 100, college_id: int | None = None) -> list[Subject]:
    query = db.query(Subject)
    if college_id is not None:
        query = query.filter(Subject.college_id == college_id)
    return query.offset(skip).limit(limit).all()


def create_subject(db: Session, data: SubjectCreate, college_id: int) -> Subject:
    subject = Subject(**data.model_dump(), college_id=college_id)
    db.add(subject)
    db.commit()
    db.refresh(subject)
    return subject


def update_subject(db: Session, subject: Subject, data: SubjectUpdate) -> Subject:
    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(subject, field, value)
    db.commit()
    db.refresh(subject)
    return subject


def delete_subject(db: Session, subject: Subject) -> None:
    db.delete(subject)
    db.commit()
