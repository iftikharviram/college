from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_permission
from app.crud.college_class import (
    create_college_class,
    delete_college_class,
    get_college_class,
    get_college_class_by_code,
    get_college_classes,
    update_college_class,
)
from app.models.user import User
from app.schemas.college_class import CollegeClassCreate, CollegeClassResponse, CollegeClassUpdate

router = APIRouter(prefix="/classes", tags=["Classes"])


@router.get("/", response_model=list[CollegeClassResponse])
def list_classes(
    skip: int = 0,
    limit: int = 100,
    academic_year_id: int | None = None,
    department_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("view_class")),
):
    return get_college_classes(
        db,
        skip=skip,
        limit=limit,
        college_id=current_user.college_id,
        academic_year_id=academic_year_id,
        department_id=department_id,
    )


@router.get("/{class_id}", response_model=CollegeClassResponse)
def read_class(
    class_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_permission("view_class"))
):
    college_class = get_college_class(db, class_id)
    if not college_class or college_class.college_id != current_user.college_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Class not found")
    return college_class


@router.post("/", response_model=CollegeClassResponse, status_code=status.HTTP_201_CREATED)
def create_new_class(
    data: CollegeClassCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("create_class")),
):
    from app.crud.academic_year import get_academic_year, get_current_academic_year

    if data.academic_year_id is None:
        academic_year = get_current_academic_year(db, college_id=current_user.college_id)
        if not academic_year:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No current academic year set")
        data = data.model_copy(update={"academic_year_id": academic_year.id})
    else:
        academic_year = get_academic_year(db, data.academic_year_id)
        if not academic_year or academic_year.college_id != current_user.college_id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Academic year not found")
    # The same code ("CLS06" / "Class 6") recurs every academic year, so the
    # duplicate check is scoped to one year.
    if get_college_class_by_code(db, data.code, college_id=current_user.college_id, academic_year_id=academic_year.id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Class code already exists in this academic year"
        )
    return create_college_class(db, data, college_id=current_user.college_id)


@router.patch("/{class_id}", response_model=CollegeClassResponse)
def update_existing_class(
    class_id: int,
    data: CollegeClassUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("update_class")),
):
    college_class = get_college_class(db, class_id)
    if not college_class or college_class.college_id != current_user.college_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Class not found")
    update_data = data.model_dump(exclude_unset=True)
    new_code = update_data.get("code", college_class.code)
    new_year_id = update_data.get("academic_year_id", college_class.academic_year_id)
    if new_code != college_class.code or new_year_id != college_class.academic_year_id:
        clash = get_college_class_by_code(db, new_code, college_id=current_user.college_id, academic_year_id=new_year_id)
        if clash and clash.id != college_class.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Class code already exists in this academic year"
            )
    return update_college_class(db, college_class, data)


@router.delete("/{class_id}", response_model=CollegeClassResponse)
def delete_existing_class(
    class_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_permission("delete_class"))
):
    college_class = get_college_class(db, class_id)
    if not college_class or college_class.college_id != current_user.college_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Class not found")
    from app.models.exam import Exam
    from app.models.student import Student

    if db.query(Student.id).filter(Student.class_id == class_id).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Cannot delete: class still has enrolled students"
        )
    if db.query(Exam.id).filter(Exam.class_id == class_id).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Cannot delete: class has exams and results history"
        )
    delete_college_class(db, college_class)
    return college_class
