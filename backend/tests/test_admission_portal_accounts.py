"""Confirming an admission must mint the student's and the family's logins.

Run from backend/:
    python -m pytest tests/test_admission_portal_accounts.py -v

Covers the contract requested for the Registrar Portal:

- Approving an application creates TWO logins in one step - the **student**
  (`2026-10A-1001` -> `202610a1001`) and ONE **family** login
  (`FAM-1-1001` -> `fam11001`) that opens every child of the household;
- the passwords are returned exactly ONCE, in the approving response, and
  both accounts are locked to a forced password change;
- the accounts appear straight away in the Staff Accounts pane
  (`GET /users/?search=...`) like any hand-created login;
- enrolling later never re-keys or duplicates an existing login;
- a sibling admitted into the same household REUSES the family login, so
  the original family password keeps working and now shows both children.

Everything runs inside a throwaway college which the module teardown
removes, so the seeded demo data stays untouched.
"""

import uuid

import pytest
from fastapi.testclient import TestClient

from app.core.database import SessionLocal
from app.core.deps import PASSWORD_CHANGE_DETAIL
from app.core.security import hash_password
from app.main import app
from app.models.college import College
from app.models.family import Family
from app.models.parent import Parent
from app.models.role import Role
from app.models.student import Student
from app.models.user import User
from app.services.college_accounts import derive_username

BASE = "/api/v1"


@pytest.fixture(scope="module")
def client():
    # Context manager runs the lifespan: create_all + RBAC schema + permissions.
    with TestClient(app) as test_client:
        yield test_client


def _login(test_client: TestClient, username: str, password: str) -> dict:
    response = test_client.post(f"{BASE}/auth/login", json={"username": username, "password": password})
    assert response.status_code == 200, f"login {username} failed: {response.text}"
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture(scope="module")
def env(client) -> dict:
    """A throwaway college with its own College Admin (all portal permissions)."""
    db = SessionLocal()
    tag = uuid.uuid4().hex[:8]
    admin_role = db.query(Role).filter(Role.name == "Admin", Role.college_id.is_(None)).first()
    assert admin_role is not None, "built-in Admin role missing"

    college = College(
        name=f"Admissions {tag}",
        code=f"ADV{tag[:6]}",
        campus_code=None,
        is_active=True,
    )
    db.add(college)
    db.flush()
    username = f"adv{tag[:6]}"
    admin = User(
        email=f"{username}@admission.edu",
        username=username,
        password_hash=hash_password("adv12345"),
        first_name="Admissions",
        last_name="Admin",
        is_active=True,
        college_id=college.id,
        role_id=admin_role.id,
    )
    db.add(admin)
    db.flush()
    snapshot = {"tag": tag, "college": college.id, "admin": username, "admin_password": "adv12345"}
    # Commit BEFORE closing: Session.close() rolls back any pending work, and
    # plain values must be snapshotted first (expire_on_commit).
    db.commit()
    db.close()

    snapshot["headers"] = _login(client, snapshot["admin"], snapshot["admin_password"])
    return snapshot


@pytest.fixture(scope="module", autouse=True)
def _cleanup_throwaway_college(env):
    """Remove the throwaway college and every row hanging off it.

    Without this every pytest run leaks a tenant, an Admin login, an
    application, a student, a family and their two logins into the live
    database.
    """
    yield
    from sqlalchemy import text

    db = SessionLocal()
    cid = env["college"]
    user_ids = [u.id for u in db.query(User).filter(User.college_id == cid).all()]
    uph = ", ".join(str(i) for i in user_ids) or "NULL"
    statements = [
        f"DELETE FROM audit_logs WHERE college_id = {cid} OR actor_id IN ({uph})",
        f"DELETE FROM login_history WHERE college_id = {cid}",
        f"DELETE FROM notifications WHERE user_id IN ({uph})",
        f"DELETE FROM student_documents WHERE college_id = {cid}",
        f"DELETE FROM student_changes WHERE college_id = {cid}",
        f"DELETE FROM student_enrollments WHERE college_id = {cid}",
        f"DELETE FROM student_fee_assignments WHERE college_id = {cid}",
        f"DELETE FROM fee_invoices WHERE college_id = {cid}",
        f"DELETE FROM student_parent WHERE student_id IN "
        f"(SELECT id FROM students WHERE college_id = {cid}) OR parent_id IN "
        f"(SELECT id FROM parents WHERE college_id = {cid})",
        f"DELETE FROM student_admissions WHERE college_id = {cid}",
        f"DELETE FROM admission_inquiries WHERE college_id = {cid}",
        f"DELETE FROM admission_number_sequences WHERE college_id = {cid}",
        f"DELETE FROM students WHERE college_id = {cid}",
        f"DELETE FROM parents WHERE college_id = {cid}",
        f"DELETE FROM families WHERE college_id = {cid}",
        f"DELETE FROM class_subjects WHERE class_id IN (SELECT id FROM classes WHERE college_id = {cid})",
        f"DELETE FROM section_subjects WHERE college_id = {cid}",
        f"DELETE FROM sections WHERE college_id = {cid}",
        f"DELETE FROM classes WHERE college_id = {cid}",
        f"DELETE FROM academic_years WHERE college_id = {cid}",
        f"DELETE FROM user_roles WHERE user_id IN ({uph})",
        f"DELETE FROM users WHERE college_id = {cid}",
        f"DELETE FROM colleges WHERE id = {cid}",
    ]
    try:
        for statement in statements:
            db.execute(text(statement))
        db.commit()
    finally:
        db.close()


@pytest.fixture(scope="module")
def placement(client, env) -> dict:
    """Academic year + class + section for the throwaway college."""
    headers = env["headers"]
    year = client.post(
        f"{BASE}/academic-years/",
        headers=headers,
        json={
            "name": f"AY {env['tag'][:6]}",
            "start_date": "2026-01-01",
            "end_date": "2026-12-31",
            "is_current": True,
        },
    )
    assert year.status_code == 201, year.text

    college_class = client.post(
        f"{BASE}/classes/",
        headers=headers,
        json={"name": "Class 10", "code": f"C10{env['tag'][:4]}", "academic_year_id": year.json()["id"]},
    )
    assert college_class.status_code == 201, college_class.text

    section = client.post(
        f"{BASE}/sections/",
        headers=headers,
        json={"name": "A", "capacity": 40, "class_id": college_class.json()["id"]},
    )
    assert section.status_code == 201, section.text

    return {"year": year.json(), "class": college_class.json(), "section": section.json()}


def _application_payload(env: dict, placement: dict, *, tag_suffix: str = "") -> dict:
    return {
        "first_name": "Ali",
        "last_name": f"Khan{tag_suffix}",
        "date_of_birth": "2014-05-05",
        "gender": "male",
        "father_name": "Razzaq Khan",
        "father_phone": "03001112223",
        "mother_name": "Sana Khan",
        "mother_phone": "03001112224",
        "guardian_name": "Razzaq Khan",
        "guardian_relationship": "Father",
        "guardian_phone": "03001112223",
        "email": "razzaq.khan@example.com",
        "address": "12 College Road",
        "academic_year_id": placement["year"]["id"],
        "class_id": placement["class"]["id"],
        "section_id": placement["section"]["id"],
        "admission_date": "2026-02-01",
    }


def _create_and_submit(client: TestClient, env: dict, payload: dict) -> int:
    created = client.post(f"{BASE}/admissions/", headers=env["headers"], json=payload)
    assert created.status_code == 201, created.text
    admission_id = created.json()["id"]
    submitted = client.post(f"{BASE}/admissions/{admission_id}/submit", headers=env["headers"])
    assert submitted.status_code == 200, submitted.text
    return admission_id


@pytest.fixture(scope="module")
def approved(client, env, placement) -> dict:
    """One application taken all the way to `approved` (the confirmation step)."""
    admission_id = _create_and_submit(client, env, _application_payload(env, placement))
    response = client.post(f"{BASE}/admissions/{admission_id}/approve", headers=env["headers"])
    assert response.status_code == 200, response.text
    body = response.json()
    body["admission_id"] = admission_id

    # Snapshot the user primary keys so later tests can prove the accounts
    # created here are the very same rows (never re-created).
    student_cred = _credential(body, "student")
    family_cred = _credential(body, "family")
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.username == student_cred["username"]).first()
        assert user is not None
        body["_student_user_id"] = user.id
        family_user = db.query(User).filter(User.username == family_cred["username"]).first()
        assert family_user is not None
        body["_family_user_id"] = family_user.id
    finally:
        db.close()
    return body


def _credential(body: dict, kind: str) -> dict:
    matches = [c for c in body["credentials"] if c["kind"] == kind]
    assert len(matches) == 1, f"expected exactly one {kind} credential, got {body['credentials']}"
    return matches[0]


# --------------------------------------------------------------------- tests


def test_approve_creates_student_and_family_logins(client, env, approved):
    """Approving mints BOTH logins and hands them over exactly once."""
    body = approved
    assert body["status"] == "approved"
    assert body["admission_number"], "approval must mint the admission number"
    assert body["student_id"], "approval must materialise the student row"

    creds = body["credentials"]
    assert len(creds) == 2, f"approve must return student + family logins, got {creds}"
    assert {c["kind"] for c in creds} == {"student", "family"}

    student_cred = _credential(body, "student")
    family_cred = _credential(body, "family")

    # Passwords are real, non-empty and only ever returned here.
    assert len(student_cred["password"]) >= 8
    assert len(family_cred["password"]) >= 8
    assert student_cred["must_change_password"] is True
    assert family_cred["must_change_password"] is True

    db = SessionLocal()
    try:
        student = db.query(Student).filter(Student.id == body["student_id"]).first()
        assert student is not None
        # IDs are derived from the person's own code, exactly like the
        # hand-made accounts in the College Accounts pane.
        assert student_cred["username"].startswith(derive_username(student.student_id))
        assert student_cred["code"] == student.student_id

        family = db.get(Family, student.family_id)
        assert family is not None, "approval must open (or join) a household"
        assert family_cred["username"].startswith("fam")
        assert family_cred["code"] == family.family_code

        # Both logins exist, are active, belong to THIS tenant and are locked
        # to a forced password change.
        student_user = db.get(User, student.user_id)
        family_user = db.get(User, family.user_id)
        assert student_user is not None and family_user is not None
        for user, expected_role, expected_username in (
            (student_user, "Student", student_cred["username"]),
            (family_user, "Parent", family_cred["username"]),
        ):
            assert user.username == expected_username
            assert user.is_active is True
            assert user.college_id == env["college"]
            assert user.must_change_password is True
            assert user.role is not None and user.role.name == expected_role
            assert user.password_hash != family_cred["password"], "password must be stored hashed"

        # The guardians carry the family login too, so parent pages resolve.
        guardians = db.query(Parent).filter(Parent.family_id == family.id).all()
        assert guardians, "household must have at least one guardian"
        assert any(g.user_id == family_user.id for g in guardians)

        # The student is linked to the household (siblings + parent pages).
        assert student.family_id == family.id
        assert student.parents, "student must be linked to its guardians"
    finally:
        db.close()


def test_new_logins_appear_in_the_staff_accounts_pane(client, env, approved):
    """The auto-created accounts show up in Staff Accounts like any other."""
    headers = env["headers"]
    for cred in approved["credentials"]:
        response = client.get(f"{BASE}/users/", headers=headers, params={"search": cred["username"]})
        assert response.status_code == 200, response.text
        hits = [u for u in response.json() if u["username"] == cred["username"]]
        assert len(hits) == 1, f"{cred['username']} is missing from the Staff Accounts pane"
        row = hits[0]
        assert row["college_id"] == env["college"]
        assert row["is_active"] is True
        assert row["role"] is not None
        assert row["role"]["name"] in ("Student", "Parent")
        # Still on its generated password - nobody has signed in yet.
        assert row["must_change_password"] is True
        assert row["permissions"], "the account must carry its role's permissions"


def test_student_login_is_forced_to_change_password(client, env, approved):
    """The generated password opens the account, but only to the change screen."""
    student_cred = _credential(approved, "student")
    headers = _login(client, student_cred["username"], student_cred["password"])

    me = client.get(f"{BASE}/auth/me", headers=headers)
    assert me.status_code == 200, me.text
    body = me.json()
    assert body["must_change_password"] is True
    assert body["role"]["name"] == "Student"

    # Every data endpoint stays locked until the password is replaced.
    locked = client.get(f"{BASE}/students/me", headers=headers)
    assert locked.status_code == 403, locked.text
    assert locked.json()["detail"] == PASSWORD_CHANGE_DETAIL

    new_password = "StudentPass123!"
    changed = client.post(
        f"{BASE}/auth/change-password",
        headers=headers,
        json={"old_password": student_cred["password"], "new_password": new_password},
    )
    assert changed.status_code == 200, changed.text

    # The lock lifts and the student's own profile opens.
    unlocked = client.get(f"{BASE}/students/me", headers=headers)
    assert unlocked.status_code == 200, unlocked.text
    assert unlocked.json()["first_name"] == "Ali"

    # Remember the replacement so later tests can sign in again.
    student_cred["password"] = new_password


def test_family_login_sees_the_child(client, env, approved):
    """The household password opens every child of the family."""
    family_cred = _credential(approved, "family")
    headers = _login(client, family_cred["username"], family_cred["password"])

    # Same forced change as the student account.
    locked = client.get(f"{BASE}/students/my-children", headers=headers)
    assert locked.status_code == 403
    assert locked.json()["detail"] == PASSWORD_CHANGE_DETAIL

    new_password = "FamilyPass123!"
    changed = client.post(
        f"{BASE}/auth/change-password",
        headers=headers,
        json={"old_password": family_cred["password"], "new_password": new_password},
    )
    assert changed.status_code == 200, changed.text
    family_cred["password"] = new_password

    children = client.get(f"{BASE}/students/my-children", headers=headers)
    assert children.status_code == 200, children.text
    names = [c["first_name"] for c in children.json()]
    assert "Ali" in names, f"family login must see its child, got {names}"


def test_enroll_is_idempotent(client, env, approved):
    """Enrolling after approval must never re-issue or re-key the logins."""
    headers = env["headers"]
    admission_id = approved["admission_id"]

    response = client.post(f"{BASE}/admissions/{admission_id}/enroll", headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()

    assert body["status"] == "enrolled"
    # The safety net found both accounts already in place: nothing new to hand out.
    assert body["credentials"] == [], "enroll must not mint a second set of logins"

    # The originals are untouched - no password rotation, no new username.
    db = SessionLocal()
    try:
        original_usernames = {c["username"] for c in approved["credentials"]}
        for username in original_usernames:
            user = db.query(User).filter(User.username == username).first()
            assert user is not None, f"{username} disappeared on enroll"
            assert user.is_active is True
            assert user.college_id == env["college"]
        # Both rows are still the ones approve created (same primary keys).
        student_cred = _credential(approved, "student")
        student_user = db.query(User).filter(User.username == student_cred["username"]).first()
        assert student_user is not None
        assert student_user.id == approved["_student_user_id"]
    finally:
        db.close()

    # Re-approving is refused by the state machine (409), so the credentials
    # endpoint can only ever be reached once per application.
    again = client.post(f"{BASE}/admissions/{admission_id}/approve", headers=headers)
    assert again.status_code == 409, again.text


def test_sibling_admission_reuses_the_family_login(client, env, placement, approved):
    """A second child joins the SAME household login - no second family ID."""
    headers = env["headers"]
    # Same father/guardian phone -> the guardians (and their family) are reused.
    payload = _application_payload(env, placement, tag_suffix=" Junior")
    payload["first_name"] = "Bilal"
    sibling_id = _create_and_submit(client, env, payload)

    response = client.post(f"{BASE}/admissions/{sibling_id}/approve", headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()

    # Only the NEW student gets a login; the family keeps the one it has.
    student_cred = _credential(body, "student")
    assert not [c for c in body["credentials"] if c["kind"] == "family"], (
        "the household already owns a login - it must not be re-created"
    )

    # The SAME credential record as before (the family test already rotated
    # this password on first login, so it now holds the current one).
    family_cred = _credential(approved, "family")

    db = SessionLocal()
    try:
        student = db.query(Student).filter(Student.id == body["student_id"]).first()
        assert student is not None
        assert student_cred["username"].startswith(derive_username(student.student_id))
        assert student_cred["username"] != _credential(approved, "student")["username"]

        family = db.get(Family, student.family_id)
        assert family is not None
        # Same household, same login as before.
        assert family.family_code == family_cred["code"]
        assert family.user is not None
        assert family.user.username == family_cred["username"]
        assert family.user.id == approved["_family_user_id"], "the family row must not be re-keyed"
        assert len({s.user_id for s in family.students if s.user_id}) == 2, (
            "both siblings must carry their own student login"
        )
    finally:
        db.close()

    # The family password now opens BOTH children - nothing was reissued.
    family_headers = _login(client, family_cred["username"], family_cred["password"])
    children = client.get(f"{BASE}/students/my-children", headers=family_headers)
    assert children.status_code == 200, children.text
    names = {c["first_name"] for c in children.json()}
    assert {"Ali", "Bilal"} <= names, f"family login must see both children, got {names}"


def test_enroll_creates_missing_logins_for_legacy_applications(client, env, placement):
    """Safety net: an application approved BEFORE this feature existed (or an
    imported one) has no logins at all - enrolling must create them rather
    than leave an enrolled student unable to sign in.

    Needs its own application: the shared `approved` fixture is already
    enrolled (and therefore past the state transition) by the test above.
    """
    headers = env["headers"]
    payload = _application_payload(env, placement, tag_suffix=" Legacy")
    payload["first_name"] = "Legacy"
    payload["father_phone"] = "03005556667"
    payload["mother_phone"] = "03005556668"
    payload["guardian_phone"] = "03005556667"
    admission_id = _create_and_submit(client, env, payload)

    approved_resp = client.post(f"{BASE}/admissions/{admission_id}/approve", headers=headers)
    assert approved_resp.status_code == 200, approved_resp.text
    minted = approved_resp.json()
    assert len(minted["credentials"]) == 2, "approval must mint both logins"

    # Simulate the legacy state: the student's and the family's logins were
    # never created (their user rows do not exist at all).
    db = SessionLocal()
    try:
        student = db.query(Student).filter(Student.id == minted["student_id"]).first()
        assert student is not None
        family = db.get(Family, student.family_id)
        assert family is not None
        doomed = [uid for uid in (student.user_id, family.user_id) if uid is not None]
        assert len(doomed) == 2, "fixture must start with both logins in place"
        for uid in doomed:
            db.delete(db.get(User, uid))
        db.commit()
        db.refresh(student)
        db.refresh(family)
        assert student.user_id is None
        assert family.user_id is None
    finally:
        db.close()

    response = client.post(f"{BASE}/admissions/{admission_id}/enroll", headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()

    assert body["status"] == "enrolled"
    creds = body["credentials"]
    assert len(creds) == 2, f"the safety net must mint both missing logins, got {creds}"
    assert {c["kind"] for c in creds} == {"student", "family"}

    # Same derived IDs as before (the old rows are gone, so the names are free
    # again) and still locked to a forced password change.
    original = {c["kind"]: c["username"] for c in minted["credentials"]}
    for cred in creds:
        assert cred["username"] == original[cred["kind"]]
        assert cred["password"]
        assert cred["must_change_password"] is True

    # And the fresh student login actually works.
    student_cred = next(c for c in creds if c["kind"] == "student")
    fresh = _login(client, student_cred["username"], student_cred["password"])
    me = client.get(f"{BASE}/auth/me", headers=fresh)
    assert me.status_code == 200, me.text
    assert me.json()["must_change_password"] is True
