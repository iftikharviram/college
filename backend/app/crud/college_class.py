from sqlalchemy.orm import Session

from app.models.college_class import CollegeClass
from app.models.subject import Subject
from app.schemas.college_class import CollegeClassCreate, CollegeClassUpdate


def get_college_class(db: Session, class_id: int) -> CollegeClass | None:
    return db.query(CollegeClass).filter(CollegeClass.id == class_id).first()


def get_college_class_by_code(
    db: Session, code: str, college_id: int, academic_year_id: int | None = None
) -> CollegeClass | None:
    """Class codes repeat across academic years, so the caller decides scope."""
    query = db.query(CollegeClass).filter(CollegeClass.code == code, CollegeClass.college_id == college_id)
    if academic_year_id is not None:
        query = query.filter(CollegeClass.academic_year_id == academic_year_id)
    return query.first()


def get_college_classes(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    college_id: int | None = None,
    academic_year_id: int | None = None,
    department_id: int | None = None,
) -> list[CollegeClass]:
    query = db.query(CollegeClass)
    if college_id is not None:
        query = query.filter(CollegeClass.college_id == college_id)
    if academic_year_id is not None:
        query = query.filter(CollegeClass.academic_year_id == academic_year_id)
    if department_id is not None:
        query = query.filter(CollegeClass.department_id == department_id)
    return query.offset(skip).limit(limit).all()


def create_college_class(db: Session, data: CollegeClassCreate, college_id: int) -> CollegeClass:
    subject_ids = data.subject_ids
    create_data = data.model_dump(exclude={"subject_ids"})
    college_class = CollegeClass(**create_data, college_id=college_id)
    if subject_ids:
        college_class.subjects = db.query(Subject).filter(Subject.id.in_(subject_ids)).all()
    db.add(college_class)
    db.commit()
    db.refresh(college_class)
    return college_class


def update_college_class(db: Session, college_class: CollegeClass, data: CollegeClassUpdate) -> CollegeClass:
    update_data = data.model_dump(exclude_unset=True)
    if "subject_ids" in update_data:
        sub_ids = update_data.pop("subject_ids")
        if sub_ids is not None:
            college_class.subjects = db.query(Subject).filter(Subject.id.in_(sub_ids)).all()
        else:
            college_class.subjects = []
    for field, value in update_data.items():
        setattr(college_class, field, value)
    db.commit()
    db.refresh(college_class)
    return college_class


def delete_college_class(db: Session, college_class: CollegeClass) -> None:
    db.delete(college_class)
    db.commit()
