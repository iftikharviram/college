from datetime import date, datetime, timedelta

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.academic_year import AcademicYear
from app.models.attendance import Attendance, AttendanceDetail
from app.models.exam import Exam
from app.models.fee_invoice import FeeInvoice
from app.models.fee_payment import FeePayment
from app.models.college_class import CollegeClass
from app.models.student import Student
from app.models.subject import Subject
from app.models.teacher import Teacher
from app.schemas.dashboard import AttendanceSummary, DashboardResponse, ExamSummary, FeeSummary, RecentItem


def get_dashboard_summary(db: Session, college_id: int) -> DashboardResponse:
    academic_year = db.query(AcademicYear).filter(
        AcademicYear.college_id == college_id,
        AcademicYear.is_current.is_(True),
    ).first()
    academic_year_name = academic_year.name if academic_year else ""

    total_students = db.query(func.count(Student.id)).filter(
        Student.college_id == college_id,
        Student.enrollment_status == "active",
    ).scalar() or 0

    total_teachers = db.query(func.count(Teacher.id)).filter(
        Teacher.college_id == college_id,
        Teacher.employment_status == "active",
    ).scalar() or 0

    total_classes = db.query(func.count(CollegeClass.id)).filter(
        CollegeClass.college_id == college_id,
    ).scalar() or 0

    total_subjects = db.query(func.count(Subject.id)).filter(
        Subject.college_id == college_id,
    ).scalar() or 0

    today = date.today()
    today_stats = (
        db.query(
            AttendanceDetail.status,
            func.count(AttendanceDetail.id).label("cnt"),
        )
        .join(Attendance, Attendance.id == AttendanceDetail.attendance_id)
        .filter(
            Attendance.college_id == college_id,
            Attendance.date == today,
        )
        .group_by(AttendanceDetail.status)
        .all()
    )
    counts = {status: cnt for status, cnt in today_stats}
    present = counts.get("present", 0)
    absent = counts.get("absent", 0)
    late = counts.get("late", 0)
    leave = counts.get("leave", 0)
    total = present + absent + late + leave
    today_attendance_summary = AttendanceSummary(
        present=present,
        absent=absent,
        late=late,
        leave=leave,
        total=total,
    )

    first_of_month = today.replace(day=1)
    monthly_collection = db.query(func.coalesce(func.sum(FeePayment.amount_paid), 0)).filter(
        FeePayment.college_id == college_id,
        FeePayment.payment_date >= first_of_month,
        FeePayment.payment_date <= today,
    ).scalar() or 0.0

    outstanding = db.query(func.coalesce(func.sum(FeeInvoice.amount - FeeInvoice.paid_amount), 0)).filter(
        FeeInvoice.college_id == college_id,
        FeeInvoice.status.in_(["pending", "partially_paid"]),
    ).scalar() or 0.0

    total_invoices = db.query(func.count(FeeInvoice.id)).filter(
        FeeInvoice.college_id == college_id,
    ).scalar() or 0

    paid_invoices = db.query(func.count(FeeInvoice.id)).filter(
        FeeInvoice.college_id == college_id,
        FeeInvoice.status == "paid",
    ).scalar() or 0

    overdue = db.query(func.count(FeeInvoice.id)).filter(
        FeeInvoice.college_id == college_id,
        FeeInvoice.due_date < today,
        FeeInvoice.status.in_(["pending", "partially_paid"]),
    ).scalar() or 0

    total_exams = db.query(func.count(Exam.id)).filter(
        Exam.college_id == college_id,
    ).scalar() or 0

    published_exams = db.query(func.count(Exam.id)).filter(
        Exam.college_id == college_id,
        Exam.is_published.is_(True),
    ).scalar() or 0

    upcoming_exams = db.query(func.count(Exam.id)).filter(
        Exam.college_id == college_id,
        Exam.start_date >= today,
        Exam.is_published.is_(False),
    ).scalar() or 0

    recent_students_q = db.query(Student).filter(
        Student.college_id == college_id,
    ).order_by(Student.created_at.desc()).limit(5).all()

    recent_students = [
        RecentItem(id=s.id, title=f"{s.first_name} {s.last_name}", subtitle=s.student_id)
        for s in recent_students_q
    ]

    recent_payments_q = db.query(FeePayment).filter(
        FeePayment.college_id == college_id,
    ).order_by(FeePayment.created_at.desc()).limit(5).all()

    recent_payments = [
        RecentItem(
            id=p.id,
            title=f"Rs. {p.amount_paid:.0f}",
            subtitle=p.payment_date.isoformat() if p.payment_date else "",
        )
        for p in recent_payments_q
    ]

    return DashboardResponse(
        total_students=total_students,
        total_teachers=total_teachers,
        total_classes=total_classes,
        total_subjects=total_subjects,
        active_academic_year=academic_year_name,
        today_attendance=today_attendance_summary,
        fee_summary=FeeSummary(
            monthly_collection=monthly_collection,
            outstanding=outstanding,
            total_invoices=total_invoices,
            paid_invoices=paid_invoices,
            overdue_invoices=overdue,
        ),
        exam_summary=ExamSummary(
            total=total_exams,
            published=published_exams,
            upcoming=upcoming_exams,
        ),
        recent_students=recent_students,
        recent_payments=recent_payments,
    )
