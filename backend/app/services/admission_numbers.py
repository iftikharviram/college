"""Per-college, per-year number generation (admission numbers, certificates).

Format: ``<COLLEGE CODE>-<YEAR>-<00001>`` e.g. ``GVHS001-2026-00001``.
Uniqueness is scoped to the college (a DB constraint backs it up), so two
tenants may both hand out -00001. The counter row is bumped atomically with
``INSERT ... ON CONFLICT DO UPDATE ... RETURNING`` so concurrent approvals
never share a number.
"""

from __future__ import annotations

from datetime import date

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.models.admission import AdmissionNumberSequence
from app.models.college import College


def _next(db: Session, college_id: int, year: int, kind: str) -> int:
    stmt = (
        pg_insert(AdmissionNumberSequence)
        .values(college_id=college_id, year=year, kind=kind, last_number=1)
        .on_conflict_do_update(
            index_elements=["college_id", "year", "kind"],
            set_={
                "last_number": AdmissionNumberSequence.last_number + 1,
                "updated_at": func.now(),
            },
        )
        .returning(AdmissionNumberSequence.last_number)
    )
    return int(db.execute(stmt).scalar_one())


def next_admission_number(db: Session, college_id: int, when: date | None = None) -> str:
    """``GVHS001-2026-00001`` - unique within this college for this year."""
    college = db.get(College, college_id)
    if college is None:
        raise ValueError("College not found")
    year = (when or date.today()).year
    seq = _next(db, college_id, year, "admission")
    return f"{college.code}-{year}-{seq:05d}"


def next_certificate_number(db: Session, college_id: int, when: date | None = None) -> str:
    """``GVHS001-2026-LC0001`` - leaving/transfer certificate numbering."""
    college = db.get(College, college_id)
    if college is None:
        raise ValueError("College not found")
    year = (when or date.today()).year
    seq = _next(db, college_id, year, "certificate")
    return f"{college.code}-{year}-LC{seq:04d}"


def max_sequence(db: Session, college_id: int, year: int, kind: str = "admission") -> int:
    """Current counter value (used by the startup backfill to stay ahead of
    numbers written directly into ``students`` by older releases)."""
    value = db.execute(
        select(func.max(AdmissionNumberSequence.last_number)).where(
            AdmissionNumberSequence.college_id == college_id,
            AdmissionNumberSequence.year == year,
            AdmissionNumberSequence.kind == kind,
        )
    ).scalar()
    return int(value or 0)
