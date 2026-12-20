from datetime import date, datetime

from pydantic import BaseModel


class AttendanceSummary(BaseModel):
    present: int = 0
    absent: int = 0
    late: int = 0
    leave: int = 0
    total: int = 0


class FeeSummary(BaseModel):
    monthly_collection: float = 0.0
    outstanding: float = 0.0
    total_invoices: int = 0
    paid_invoices: int = 0
    overdue_invoices: int = 0


class ExamSummary(BaseModel):
    total: int = 0
    published: int = 0
    upcoming: int = 0


class RecentItem(BaseModel):
    id: int
    title: str
    subtitle: str


class DashboardResponse(BaseModel):
    total_students: int = 0
    total_teachers: int = 0
    total_classes: int = 0
    total_subjects: int = 0
    active_academic_year: str = ""
    today_attendance: AttendanceSummary = AttendanceSummary()
    fee_summary: FeeSummary = FeeSummary()
    exam_summary: ExamSummary = ExamSummary()
    recent_students: list[RecentItem] = []
    recent_payments: list[RecentItem] = []


# --- Teacher portal dashboard (scoped to what THIS teacher teaches) ---


class TeacherPeriod(BaseModel):
    period_name: str
    start_time: str
    end_time: str
    subject: str
    class_name: str
    section_name: str
    room: str


class UpcomingExam(BaseModel):
    id: int
    name: str
    exam_type: str
    start_date: date | None = None
    end_date: date | None = None
    is_published: bool = False


class NoticeItem(BaseModel):
    id: int
    title: str
    created_at: datetime


class TeacherDashboardResponse(BaseModel):
    full_name: str = ""
    employee_id: str = ""
    assigned_sections: int = 0
    today_classes: int = 0
    attendance_pending: int = 0
    total_students: int = 0
    homework_pending: int = 0
    upcoming_exams: list[UpcomingExam] = []
    upcoming_exams_count: int = 0
    notices: list[NoticeItem] = []
    notices_count: int = 0
    today_timetable: list[TeacherPeriod] = []
