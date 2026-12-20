"""College-configurable financial approval thresholds."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.college import College
from app.schemas.financial import FinanceSettings, FinanceSettingsUpdate


def get_finance_settings(db: Session, college_id: int) -> FinanceSettings:
    college = db.get(College, college_id)
    if college is None:
        return FinanceSettings(
            expense_approval_threshold=0.0, concession_approval_threshold=0.0, payroll_requires_approval=True
        )
    return FinanceSettings(
        expense_approval_threshold=float(college.expense_approval_threshold or 0.0),
        concession_approval_threshold=float(college.concession_approval_threshold or 0.0),
        payroll_requires_approval=bool(college.payroll_requires_approval),
    )


def update_finance_settings(db: Session, college_id: int, data: FinanceSettingsUpdate) -> College:
    college = db.get(College, college_id)
    if college is None:
        raise ValueError("College not found")
    for field, value in data.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(college, field, value)
    db.add(college)
    db.flush()
    return college
