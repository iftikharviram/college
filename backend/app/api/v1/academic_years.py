from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_permission
from app.crud.academic_year import (
    create_academic_year,
    delete_academic_year,
    get_academic_year,
    get_academic_year_by_name,
    get_academic_years,
    get_current_academic_year,
    update_academic_year,
)
from app.models.user import User
from app.schemas.academic_year import AcademicYearCreate, AcademicYearResponse, AcademicYearUpdate

router = APIRouter(prefix="/academic-years", tags=["Academic Years"])


@router.get("/", response_model=list[AcademicYearResponse])
def list_academic_years(
    skip: int = 0, limit: int = 100, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):
    return get_academic_years(db, skip=skip, limit=limit, college_id=current_user.college_id)


@router.get("/current", response_model=AcademicYearResponse)
def read_current_academic_year(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    academic_year = get_current_academic_year(db, college_id=current_user.college_id)
    if not academic_year:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No current academic year set")
    return academic_year


@router.get("/{academic_year_id}", response_model=AcademicYearResponse)
def read_academic_year(
    academic_year_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):
    academic_year = get_academic_year(db, academic_year_id)
    if not academic_year or academic_year.college_id != current_user.college_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Academic year not found")
    return academic_year


@router.post("/", response_model=AcademicYearResponse, status_code=status.HTTP_201_CREATED)
def create_new_academic_year(
    data: AcademicYearCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("create_academicyear")),
):
    if get_academic_year_by_name(db, data.name, college_id=current_user.college_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Academic year name already exists")
    return create_academic_year(db, data, college_id=current_user.college_id)


@router.patch("/{academic_year_id}", response_model=AcademicYearResponse)
def update_existing_academic_year(
    academic_year_id: int,
    data: AcademicYearUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("update_academicyear")),
):
    academic_year = get_academic_year(db, academic_year_id)
    if not academic_year or academic_year.college_id != current_user.college_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Academic year not found")
    return update_academic_year(db, academic_year, data)


@router.delete("/{academic_year_id}", response_model=AcademicYearResponse)
def delete_existing_academic_year(
    academic_year_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("delete_academicyear")),
):
    academic_year = get_academic_year(db, academic_year_id)
    if not academic_year or academic_year.college_id != current_user.college_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Academic year not found")

    from app.models.college_class import CollegeClass

    if db.query(CollegeClass.id).filter(CollegeClass.academic_year_id == academic_year_id).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot delete: academic year still has classes. Delete or move those classes first.",
        )
    delete_academic_year(db, academic_year)
    return academic_year
