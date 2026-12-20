"""One place where routers ask "may this login see this student / section?".

Students only ever see themselves, parents only their children and teachers
only the sections they were actually assigned - routers re-use these two
helpers instead of trusting a student_id / section_id that React sends in.
"""

from sqlalchemy.orm import Session

from app.models.student import Student
from app.models.user import User


def teacher_section_scope(db: Session, user: User) -> set[int] | None:
    """Sections a Teacher login may work with.

    Returns None for logins this rule does not apply to (superuser, Admin and
    every non-teacher role - they are gated by their own permission checks), an
    empty set for a Teacher login whose profile is not linked/assigned yet.
    """
    if user.is_superuser:
        return None
    if not user.role or user.role.name != "Teacher":
        return None
    from app.services.leave import get_teacher_for_user, get_teacher_section_ids

    teacher = get_teacher_for_user(db, user.id)
    if teacher is None:
        return set()
    return set(get_teacher_section_ids(db, teacher.id))


def can_view_student(db: Session, user: User, student: Student) -> bool:
    """True when this login may open this student's record at all."""
    if user.is_superuser:
        return True
    role_name = user.role.name if user.role else ""
    if role_name == "Admin":
        return True

    from app.services.leave import get_children_for_user, get_family_for_user, get_parent_for_user, get_student_for_user

    if role_name == "Student":
        me = get_student_for_user(db, user.id)
        return bool(me and me.id == student.id)
    if get_parent_for_user(db, user.id) or get_family_for_user(db, user.id):
        return any(c.id == student.id for c in get_children_for_user(db, user.id))
    if role_name == "Teacher":
        sections = teacher_section_scope(db, user)
        if sections is None:
            return True
        return student.section_id in sections
    # Every other login here is college staff (Admin, Accountant, Principal,
    # Registrar, custom roles) that already passed the router's
    # `view_student` permission check - the permission is the gate.
    return True
