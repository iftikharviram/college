"""College-level settings that live outside the platform-only /colleges routes.

`/colleges/*` is reserved for the platform superadmin, so a college admin cannot
read or write anything there. Anything a college admin must control for his own
campus (currently: what the student portal shows) hangs off this router.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_permission
from app.crud.college import get_college, update_college
from app.models.user import User
from app.schemas.college import CollegeUpdate

router = APIRouter(prefix="/college-settings", tags=["College Settings"])


class StudentPortalSettings(BaseModel):
    """What a student is allowed to see in his own portal."""

    show_fees_to_students: bool = True


def _require_college(current_user: User) -> int:
    if current_user.college_id is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not attached to a college")
    return current_user.college_id


@router.get("/student-portal", response_model=StudentPortalSettings)
def read_student_portal_settings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Read-only for every member of the college: students need it to know
    whether their own "My Fees" tab exists."""
    college = get_college(db, _require_college(current_user))
    if not college:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="College not found")
    return StudentPortalSettings(show_fees_to_students=bool(college.show_fees_to_students))


@router.patch("/student-portal", response_model=StudentPortalSettings)
def update_student_portal_settings(
    data: StudentPortalSettings,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("update_college")),
):
    college = get_college(db, _require_college(current_user))
    if not college:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="College not found")
    update_college(db, college, CollegeUpdate(show_fees_to_students=data.show_fees_to_students))
    return StudentPortalSettings(show_fees_to_students=bool(college.show_fees_to_students))


class AdmissionSettings(BaseModel):
    """Whether the Registrar may approve an admission himself.

    TRUE = only a holder of `manage_admission` (Principal / College Admin)
    gives the final yes; FALSE = the Registrar's approval enrolls directly.
    """

    admission_requires_approval: bool = False


@router.get("/admissions", response_model=AdmissionSettings)
def read_admission_settings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    college = get_college(db, _require_college(current_user))
    if not college:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="College not found")
    return AdmissionSettings(admission_requires_approval=bool(college.admission_requires_approval))


@router.patch("/admissions", response_model=AdmissionSettings)
def update_admission_settings(
    data: AdmissionSettings,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("update_college")),
):
    """College Admin only: hand the admission approval to the Principal."""
    college = get_college(db, _require_college(current_user))
    if not college:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="College not found")
    update_college(db, college, CollegeUpdate(admission_requires_approval=data.admission_requires_approval))
    return AdmissionSettings(admission_requires_approval=bool(college.admission_requires_approval))
