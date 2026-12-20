from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_permission
from app.crud.academic_year import get_current_academic_year
from app.crud.fee_assignment import get_student_fee_assignments
from app.crud.fee_operations import generate_initial_invoices, generate_monthly_invoices, get_fee_ledger
from app.crud.student import get_student
from app.models.academic_year import AcademicYear
from app.models.college import College
from app.models.user import User
from app.schemas.fee_operations import FeeLedgerResponse, GenerateMonthlyRequest, GenerateResult
from app.services.leave import get_children_for_user, get_student_for_user
from app.services.receipt_pdf import build_fee_slip

router = APIRouter(prefix="/fee-invoices", tags=["Fee Invoices"])


@router.post("/generate-monthly", response_model=GenerateResult)
def generate_monthly(
    data: GenerateMonthlyRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("generate_feeinvoice")),
):
    academic_year = get_current_academic_year(db, college_id=current_user.college_id)
    if not academic_year:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No current academic year set")
    academic_year_id = data.academic_year_id or academic_year.id
    try:
        result = generate_monthly_invoices(db, current_user.college_id, academic_year_id, data.year_month)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e))
    return result


@router.post("/generate-initial", response_model=GenerateResult)
def generate_initial_for_student(
    student_id: int,
    academic_year_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("generate_feeinvoice")),
):
    student = get_student(db, student_id)
    if not student or student.college_id != current_user.college_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")
    if academic_year_id is None:
        academic_year = get_current_academic_year(db, college_id=current_user.college_id)
        if not academic_year:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No current academic year set")
        academic_year_id = academic_year.id
    return generate_initial_invoices(db, student_id, academic_year_id, current_user.college_id)


def _students_may_see_fees(db: Session, college_id: int | None) -> bool:
    """Whether this college hides fees from students (default: visible)."""
    if college_id is None:
        return False
    college = db.get(College, college_id)
    return bool(college and college.show_fees_to_students)


def _assert_fee_access(db: Session, student_id: int, current_user: User) -> None:
    """Staff holding view_feeinvoice, the student themself, or a linked parent."""
    if current_user.is_superuser:
        return
    perms = current_user.role.permissions if current_user.role else []
    if any(p.codename == "view_feeinvoice" for p in perms):
        return
    role_name = current_user.role.name if current_user.role else ""
    if role_name == "Student" and not _students_may_see_fees(db, current_user.college_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your college has hidden fee information from students",
        )
    own = get_student_for_user(db, current_user.id)
    if own and own.id == student_id:
        return
    from app.services.leave import get_children_for_user

    if any(s.id == student_id for s in get_children_for_user(db, current_user.id)):
        return
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed to view this student's fees")


@router.get("/students/{student_id}/ledger", response_model=FeeLedgerResponse)
def student_fee_ledger(student_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _assert_fee_access(db, student_id, current_user)
    student = get_student(db, student_id)
    if not student or student.college_id != current_user.college_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")
    return get_fee_ledger(db, student, current_user.college_id)


@router.get("/students/{student_id}/fee-slip", response_class=Response)
def student_fee_slip_pdf(
    student_id: int,
    academic_year_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _assert_fee_access(db, student_id, current_user)
    student = get_student(db, student_id)
    if not student or student.college_id != current_user.college_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")

    if academic_year_id is None:
        academic_year = get_current_academic_year(db, college_id=current_user.college_id)
        academic_year_id = academic_year.id if academic_year else None
    if academic_year_id is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No academic year selected")

    assignments = get_student_fee_assignments(
        db, student_id=student.id, college_id=current_user.college_id, academic_year_id=academic_year_id
    )
    rows = [
        {
            "fee_head_name": a.fee_head.name if a.fee_head else f"Head {a.fee_head_id}",
            "frequency": a.frequency,
            "amount": float(a.amount),
        }
        for a in assignments
        if a.is_active
    ]

    college = db.query(College).filter(College.id == current_user.college_id).first()
    from app.services.qr import qr_url_for

    _, student_qr_url = qr_url_for(db, student.college_id, student.id, "student", student.id, created_by=current_user.id)
    db.commit()
    pdf = build_fee_slip(
        college=college,
        student=student,
        rows=rows,
        class_name=student.college_class.name if student.college_class else None,
        session_name=academic_year_id
        and db.query(AcademicYear).filter(AcademicYear.id == academic_year_id).first().name,
        qr_url=student_qr_url,
    )
    filename = f"fee-slip-{student.student_id}.pdf"
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{filename}"'},
    )
