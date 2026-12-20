from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.college_class import CollegeClass
from app.models.department import Department
from app.models.teacher import Teacher
from app.schemas.department import DepartmentCreate, DepartmentUpdate


def get_department(db: Session, department_id: int) -> Department | None:
    return db.query(Department).filter(Department.id == department_id).first()


def get_department_by_code(db: Session, college_id: int, code: str) -> Department | None:
    return db.query(Department).filter(Department.college_id == college_id, Department.code == code).first()


def get_department_by_name(db: Session, college_id: int, name: str) -> Department | None:
    return db.query(Department).filter(Department.college_id == college_id, Department.name == name).first()


def _decorate(db: Session, departments: list[Department], college_id: int) -> list[Department]:
    """Attach class/teacher counts and the head teacher's name for display."""
    if not departments:
        return departments
    ids = [d.id for d in departments]
    class_counts = dict(
        db.query(CollegeClass.department_id, func.count(CollegeClass.id))
        .filter(CollegeClass.college_id == college_id, CollegeClass.department_id.in_(ids))
        .group_by(CollegeClass.department_id)
        .all()
    )
    teacher_counts = dict(
        db.query(Teacher.department_id, func.count(Teacher.id))
        .filter(Teacher.college_id == college_id, Teacher.department_id.in_(ids))
        .group_by(Teacher.department_id)
        .all()
    )
    head_ids = {d.head_teacher_id for d in departments if d.head_teacher_id}
    head_names: dict[int, str] = {}
    if head_ids:
        head_names = {
            tid: f"{first} {last}".strip()
            for tid, first, last in db.query(Teacher.id, Teacher.first_name, Teacher.last_name)
            .filter(Teacher.id.in_(head_ids))
            .all()
        }
    for department in departments:
        department.class_count = class_counts.get(department.id, 0)  # type: ignore[attr-defined]
        department.teacher_count = teacher_counts.get(department.id, 0)  # type: ignore[attr-defined]
        department.head_teacher_name = (  # type: ignore[attr-defined]
            head_names.get(department.head_teacher_id) if department.head_teacher_id else None
        )
    return departments


def get_departments(db: Session, college_id: int, search: str | None = None) -> list[Department]:
    query = db.query(Department).filter(Department.college_id == college_id)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(Department.name.ilike(pattern) | Department.code.ilike(pattern))
    departments = query.order_by(Department.name.asc()).all()
    return _decorate(db, departments, college_id)


def get_department_with_counts(db: Session, department_id: int, college_id: int) -> Department | None:
    department = (
        db.query(Department).filter(Department.id == department_id, Department.college_id == college_id).first()
    )
    if not department:
        return None
    return _decorate(db, [department], college_id)[0]


def create_department(db: Session, data: DepartmentCreate, college_id: int) -> Department:
    department = Department(college_id=college_id, **data.model_dump())
    db.add(department)
    db.commit()
    db.refresh(department)
    return _decorate(db, [department], college_id)[0]


def update_department(db: Session, department: Department, data: DepartmentUpdate) -> Department:
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(department, field, value)
    db.commit()
    db.refresh(department)
    return _decorate(db, [department], department.college_id)[0]


def delete_department(db: Session, department: Department) -> None:
    # classes.department_id / teachers.department_id are ON DELETE SET NULL at
    # the database level, and the ORM mirrors that for the loaded relationships.
    db.delete(department)
    db.commit()
