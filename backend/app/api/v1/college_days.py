from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_permission
from app.crud.college_day import (
    create_college_day,
    delete_college_day,
    get_college_day,
    get_college_day_by_name,
    get_college_days,
    update_college_day,
)
from app.models.user import User
from app.schemas.college_day import CollegeDayCreate, CollegeDayResponse, CollegeDayUpdate

router = APIRouter(prefix="/college-days", tags=["College Days"])


@router.get("/", response_model=list[CollegeDayResponse])
def list_college_days(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("view_collegeday")),
):
    return get_college_days(db, college_id=current_user.college_id)


@router.post("/", response_model=CollegeDayResponse, status_code=status.HTTP_201_CREATED)
def create_new_college_day(
    data: CollegeDayCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("create_collegeday")),
):
    if get_college_day_by_name(db, data.day_name, current_user.college_id):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Day already exists")
    return create_college_day(db, data, college_id=current_user.college_id)


@router.patch("/{day_id}", response_model=CollegeDayResponse)
def update_existing_college_day(
    day_id: int,
    data: CollegeDayUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("update_collegeday")),
):
    college_day = get_college_day(db, day_id)
    if not college_day or college_day.college_id != current_user.college_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Day not found")
    return update_college_day(db, college_day, data)


@router.delete("/{day_id}", response_model=CollegeDayResponse)
def delete_existing_college_day(
    day_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("delete_collegeday")),
):
    college_day = get_college_day(db, day_id)
    if not college_day or college_day.college_id != current_user.college_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Day not found")
    delete_college_day(db, college_day)
    return college_day
