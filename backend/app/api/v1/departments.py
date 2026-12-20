from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_permission
from app.crud.department import (
    create_department,
    delete_department,
    get_department,
    get_department_by_code,
    get_department_by_name,
    get_department_with_counts,
    get_departments,
    update_department,
)
from app.crud.teacher import get_teacher
from app.models.user import User
from app.schemas.department import DepartmentCreate, DepartmentResponse, DepartmentUpdate

router = APIRouter(prefix="/departments", tags=["Departments"])


def _validate_head_teacher(db: Session, college_id: int, head_teacher_id: int | None) -> None:
    if head_teacher_id is None:
        return
    teacher = get_teacher(db, head_teacher_id)
    if not teacher or teacher.college_id != college_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Teacher not found")


@router.get("/", response_model=list[DepartmentResponse])
def list_departments(
    search: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("view_department")),
):
    return get_departments(db, college_id=current_user.college_id, search=search)


@router.get("/{department_id}", response_model=DepartmentResponse)
def read_department(
    department_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("view_department")),
):
    department = get_department_with_counts(db, department_id, current_user.college_id)
    if not department:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found")
    return department


@router.post("/", response_model=DepartmentResponse, status_code=status.HTTP_201_CREATED)
def create_new_department(
    data: DepartmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("create_department")),
):
    data.name = data.name.strip()
    data.code = data.code.strip().upper()
    if not data.name:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Department name is required")
    if not data.code:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Department code is required")
    if get_department_by_name(db, current_user.college_id, data.name):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="A department with this name already exists")
    if get_department_by_code(db, current_user.college_id, data.code):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="A department with this code already exists")
    _validate_head_teacher(db, current_user.college_id, data.head_teacher_id)
    return create_department(db, data, college_id=current_user.college_id)


@router.patch("/{department_id}", response_model=DepartmentResponse)
def update_existing_department(
    department_id: int,
    data: DepartmentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("update_department")),
):
    department = get_department(db, department_id)
    if not department or department.college_id != current_user.college_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found")
    if data.name is not None:
        data.name = data.name.strip()
        if not data.name:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Department name is required")
        existing = get_department_by_name(db, current_user.college_id, data.name)
        if existing and existing.id != department.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="A department with this name already exists"
            )
    if data.code is not None:
        data.code = data.code.strip().upper()
        if not data.code:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Department code is required")
        existing = get_department_by_code(db, current_user.college_id, data.code)
        if existing and existing.id != department.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="A department with this code already exists"
            )
    if "head_teacher_id" in data.model_fields_set:
        _validate_head_teacher(db, current_user.college_id, data.head_teacher_id)
    return update_department(db, department, data)


@router.delete("/{department_id}", response_model=DepartmentResponse)
def delete_existing_department(
    department_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("delete_department")),
):
    department = get_department(db, department_id)
    if not department or department.college_id != current_user.college_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found")
    response = DepartmentResponse.model_validate(department)
    delete_department(db, department)
    return response
