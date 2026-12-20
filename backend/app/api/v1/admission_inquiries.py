"""Admission inquiries: the pre-application CRM (phone, WhatsApp, visit...)."""

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_permission
from app.models.admission import AdmissionInquiry
from app.models.college import College
from app.models.college_class import CollegeClass
from app.models.user import User
from app.schemas.admission import (
    AdmissionCreate,
    AdmissionInquiryCreate,
    AdmissionInquiryResponse,
    AdmissionInquiryUpdate,
)
from app.services import admissions as service

router = APIRouter(prefix="/admission-inquiries", tags=["Admission Inquiries"])

STATUSES = (
    "new",
    "contacted",
    "visit_scheduled",
    "application_submitted",
    "admission_approved",
    "rejected",
    "converted",
)


def _require_college(user: User) -> int:
    if user.college_id is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="College context required")
    return user.college_id


def _get(db: Session, college_id: int, inquiry_id: int) -> AdmissionInquiry:
    inquiry = (
        db.query(AdmissionInquiry)
        .filter(AdmissionInquiry.id == inquiry_id, AdmissionInquiry.college_id == college_id)
        .first()
    )
    if inquiry is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inquiry not found")
    return inquiry


@router.get("/", response_model=list[AdmissionInquiryResponse])
def list_inquiries(
    q: str | None = Query(default=None, description="student / guardian / phone search"),
    status_filter: str | None = Query(default=None, alias="status"),
    from_date: date | None = None,
    to_date: date | None = None,
    limit: int = Query(default=200, le=500),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("view_admissioninquiry")),
):
    college_id = _require_college(current_user)
    query = db.query(AdmissionInquiry).filter(AdmissionInquiry.college_id == college_id)
    if status_filter:
        query = query.filter(AdmissionInquiry.status == status_filter)
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(
            or_(
                AdmissionInquiry.student_name.ilike(like),
                AdmissionInquiry.guardian_name.ilike(like),
                AdmissionInquiry.contact_number.ilike(like),
                AdmissionInquiry.previous_college.ilike(like),
            )
        )
    if from_date:
        query = query.filter(AdmissionInquiry.inquiry_date >= from_date)
    if to_date:
        query = query.filter(AdmissionInquiry.inquiry_date <= to_date)
    return query.order_by(AdmissionInquiry.inquiry_date.desc(), AdmissionInquiry.id.desc()).limit(limit).all()


@router.get("/{inquiry_id}", response_model=AdmissionInquiryResponse)
def read_inquiry(
    inquiry_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("view_admissioninquiry")),
):
    return _get(db, _require_college(current_user), inquiry_id)


@router.post("/", response_model=AdmissionInquiryResponse, status_code=status.HTTP_201_CREATED)
def create_inquiry(
    payload: AdmissionInquiryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("create_admissioninquiry")),
):
    college_id = _require_college(current_user)
    if payload.status not in STATUSES:
        raise HTTPException(status_code=400, detail=f"Unknown status: {payload.status}")
    data = payload.model_dump()
    if data.get("interested_class_id"):
        cls = (
            db.query(CollegeClass)
            .filter(CollegeClass.id == data["interested_class_id"], CollegeClass.college_id == college_id)
            .first()
        )
        if cls is None:
            raise HTTPException(status_code=404, detail="Class not found")
        data["interested_class_name"] = cls.name
    inquiry = AdmissionInquiry(**data, college_id=college_id)
    db.add(inquiry)
    db.commit()
    db.refresh(inquiry)
    return inquiry


@router.put("/{inquiry_id}", response_model=AdmissionInquiryResponse)
def update_inquiry(
    inquiry_id: int,
    payload: AdmissionInquiryUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("update_admissioninquiry")),
):
    college_id = _require_college(current_user)
    inquiry = _get(db, college_id, inquiry_id)
    data = payload.model_dump(exclude_unset=True)
    if data.get("status") and data["status"] not in STATUSES:
        raise HTTPException(status_code=400, detail=f"Unknown status: {data['status']}")
    if data.get("interested_class_id"):
        cls = (
            db.query(CollegeClass)
            .filter(CollegeClass.id == data["interested_class_id"], CollegeClass.college_id == college_id)
            .first()
        )
        if cls is None:
            raise HTTPException(status_code=404, detail="Class not found")
        data["interested_class_name"] = cls.name
    for field, value in data.items():
        setattr(inquiry, field, value)
    db.commit()
    db.refresh(inquiry)
    return inquiry


@router.post("/{inquiry_id}/convert", response_model=AdmissionInquiryResponse)
def convert_inquiry(
    inquiry_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("create_admission")),
):
    """Open a draft application from the inquiry and mark it converted."""
    college_id = _require_college(current_user)
    inquiry = _get(db, college_id, inquiry_id)
    if inquiry.admission_id:
        raise HTTPException(status_code=409, detail="This inquiry already produced an application")
    college = db.get(College, college_id)
    names = (inquiry.student_name or "").split(None, 1)
    payload = AdmissionCreate(
        first_name=names[0] if names else inquiry.student_name,
        last_name=names[1] if len(names) > 1 else "",
        guardian_name=inquiry.guardian_name,
        guardian_phone=inquiry.contact_number,
        father_name=inquiry.guardian_name,
        father_phone=inquiry.contact_number,
        previous_college=inquiry.previous_college,
        admission_date=inquiry.inquiry_date,
        inquiry_id=inquiry.id,
    )
    service.create_admission(db, college, current_user, payload)
    inquiry.status = "converted"
    db.commit()
    db.refresh(inquiry)
    return inquiry
