from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_permission
from app.crud.academic_year import get_current_academic_year
from app.models.lesson_plan import LessonPlan
from app.models.user import User
from app.schemas.lesson_plan import LessonPlanCreate, LessonPlanResponse, LessonPlanUpdate, SyllabusProgress
from app.services.homework import get_teacher_for_user, is_teacher_assigned

router = APIRouter(prefix="/lesson-plans", tags=["Lesson Plans"])


def _is_admin(user: User) -> bool:
    """College Admin or Principal: the logins that oversee EVERY lesson plan.

    Teachers fall through to ``_own_teacher`` and read their own plans only.
    Writes stay behind create/update/delete_lessonplan, which the Principal
    role does not hold - oversight here is read-only.
    """
    return bool(user.is_superuser or (user.role and user.role.name in ("Admin", "Principal")))


def _own_teacher(db: Session, user: User):
    teacher = get_teacher_for_user(db, user.id)
    if teacher is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only teachers keep lesson plans")
    return teacher


def _validate_target(db: Session, user: User, class_id: int, section_id: int | None, subject_id: int) -> None:
    """Class/section/subject must belong to this college (and to this teacher)."""
    from app.models.college_class import CollegeClass
    from app.models.section import Section
    from app.models.subject import Subject

    college_class = db.get(CollegeClass, class_id)
    if not college_class or college_class.college_id != user.college_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Class not found")
    if section_id is not None:
        section = db.get(Section, section_id)
        if not section or section.class_id != class_id or section.college_id != user.college_id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Section not found")
    subject = db.get(Subject, subject_id)
    if not subject or subject.college_id != user.college_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found")
    if _is_admin(user):
        return
    teacher = _own_teacher(db, user)
    if not is_teacher_assigned(db, teacher.id, class_id, section_id, subject_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You do not teach this subject in that class")


def _to_response(plan: LessonPlan) -> LessonPlanResponse:
    data = LessonPlanResponse.model_validate(plan)
    data.teacher_name = f"{plan.teacher.first_name} {plan.teacher.last_name}" if plan.teacher else None
    data.class_name = plan.college_class.name if plan.college_class else None
    data.section_name = plan.section.name if plan.section else None
    data.subject_name = plan.subject.name if plan.subject else None
    return data


@router.get("/", response_model=list[LessonPlanResponse])
def list_lesson_plans(
    class_id: int | None = None,
    section_id: int | None = None,
    subject_id: int | None = None,
    teacher_id: int | None = None,
    status_filter: str | None = Query(default=None, alias="status"),
    from_date: date | None = None,
    to_date: date | None = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("view_lessonplan")),
):
    query = db.query(LessonPlan).filter(LessonPlan.college_id == current_user.college_id)
    if not _is_admin(current_user):
        # A teacher reads their own plans only.
        teacher_id = _own_teacher(db, current_user).id
        query = query.filter(LessonPlan.teacher_id == teacher_id)
    elif teacher_id is not None:
        query = query.filter(LessonPlan.teacher_id == teacher_id)
    if class_id is not None:
        query = query.filter(LessonPlan.class_id == class_id)
    if section_id is not None:
        query = query.filter(LessonPlan.section_id == section_id)
    if subject_id is not None:
        query = query.filter(LessonPlan.subject_id == subject_id)
    if status_filter:
        query = query.filter(LessonPlan.status == status_filter)
    if from_date is not None:
        query = query.filter(LessonPlan.planned_date >= from_date)
    if to_date is not None:
        query = query.filter(LessonPlan.planned_date <= to_date)
    plans = query.order_by(LessonPlan.planned_date.desc(), LessonPlan.id.desc()).offset(skip).limit(limit).all()
    return [_to_response(p) for p in plans]


@router.get("/progress", response_model=list[SyllabusProgress])
def syllabus_progress(
    teacher_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("view_lessonplan")),
):
    """Syllabus completion: covered topics as a percentage of planned ones."""
    query = db.query(LessonPlan).filter(LessonPlan.college_id == current_user.college_id)
    if not _is_admin(current_user):
        query = query.filter(LessonPlan.teacher_id == _own_teacher(db, current_user).id)
    elif teacher_id is not None:
        query = query.filter(LessonPlan.teacher_id == teacher_id)

    results: dict[tuple[int, int, int | None], SyllabusProgress] = {}
    for plan in query.all():
        key = (plan.subject_id, plan.class_id, plan.section_id)
        entry = results.get(key)
        if entry is None:
            entry = SyllabusProgress(
                subject_id=plan.subject_id,
                subject_name=plan.subject.name if plan.subject else "",
                class_id=plan.class_id,
                class_name=plan.college_class.name if plan.college_class else "",
                section_id=plan.section_id,
                section_name=plan.section.name if plan.section else None,
            )
            results[key] = entry
        entry.planned += 1
        if plan.status == "completed":
            entry.completed += 1
    for entry in results.values():
        entry.percentage = round(100.0 * entry.completed / entry.planned, 1) if entry.planned else 0.0
    return sorted(results.values(), key=lambda e: (e.class_name, e.subject_name, e.section_name or ""))


@router.get("/{plan_id}", response_model=LessonPlanResponse)
def read_lesson_plan(
    plan_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_permission("view_lessonplan"))
):
    plan = db.get(LessonPlan, plan_id)
    if not plan or plan.college_id != current_user.college_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lesson plan not found")
    if not _is_admin(current_user) and plan.teacher_id != _own_teacher(db, current_user).id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your lesson plan")
    return _to_response(plan)


@router.post("/", response_model=LessonPlanResponse, status_code=status.HTTP_201_CREATED)
def create_lesson_plan(
    data: LessonPlanCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("create_lessonplan")),
):
    if data.status not in ("planned", "completed"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Status must be 'planned' or 'completed'")
    _validate_target(db, current_user, data.class_id, data.section_id, data.subject_id)

    teacher_id = data.teacher_id
    if _is_admin(current_user):
        if teacher_id is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="teacher_id is required")
        from app.crud.teacher import get_teacher

        teacher = get_teacher(db, teacher_id)
        if not teacher or teacher.college_id != current_user.college_id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Teacher not found")
    else:
        teacher = _own_teacher(db, current_user)
        if teacher_id is not None and teacher_id != teacher.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only plan your own lessons")
        teacher_id = teacher.id

    academic_year_id = data.academic_year_id
    if academic_year_id is None:
        year = get_current_academic_year(db, current_user.college_id)
        if not year:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No current academic year")
        academic_year_id = year.id

    plan = LessonPlan(
        college_id=current_user.college_id,
        academic_year_id=academic_year_id,
        teacher_id=teacher_id,
        class_id=data.class_id,
        section_id=data.section_id,
        subject_id=data.subject_id,
        chapter=data.chapter.strip(),
        topic=(data.topic or "").strip() or None,
        learning_objectives=data.learning_objectives,
        planned_date=data.planned_date,
        status=data.status,
        completed_date=data.completed_date,
        notes=data.notes,
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return _to_response(plan)


@router.patch("/{plan_id}", response_model=LessonPlanResponse)
def update_lesson_plan(
    plan_id: int,
    data: LessonPlanUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("update_lessonplan")),
):
    plan = db.get(LessonPlan, plan_id)
    if not plan or plan.college_id != current_user.college_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lesson plan not found")
    if not _is_admin(current_user) and plan.teacher_id != _own_teacher(db, current_user).id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your lesson plan")

    payload = data.model_dump(exclude_unset=True)
    class_id = payload.get("class_id", plan.class_id)
    section_id = payload.get("section_id", plan.section_id)
    subject_id = payload.get("subject_id", plan.subject_id)
    _validate_target(db, current_user, class_id, section_id, subject_id)
    if "status" in payload and payload["status"] not in ("planned", "completed"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Status must be 'planned' or 'completed'")
    if payload.get("status") == "completed" and "completed_date" not in payload:
        payload["completed_date"] = date.today()

    for field, value in payload.items():
        setattr(plan, field, value)
    db.commit()
    db.refresh(plan)
    return _to_response(plan)


@router.delete("/{plan_id}", response_model=LessonPlanResponse)
def delete_lesson_plan(
    plan_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_permission("delete_lessonplan"))
):
    plan = db.get(LessonPlan, plan_id)
    if not plan or plan.college_id != current_user.college_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lesson plan not found")
    if not _is_admin(current_user) and plan.teacher_id != _own_teacher(db, current_user).id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your lesson plan")
    response = _to_response(plan)
    db.delete(plan)
    db.commit()
    return response
