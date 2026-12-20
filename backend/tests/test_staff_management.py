"""Tests for the centralized user & role management module.

Run from backend/:
    python -m pytest tests/test_staff_management.py -v

Covers:
- staff account creation (login + staff record in one step) with a temporary
  password that locks every data endpoint until it is changed;
- multi-role users: the union of all assigned roles' permissions;
- tenant isolation of custom roles (one college cannot see or assign another
  college's roles, nor become platform superadmin);
- per-college permission overrides on built-in roles that do not leak to
  other tenants;
- audit log + login history rows;
- immediate effect of deactivation.

Everything runs inside dedicated throwaway colleges so the seeded demo
college (and the tests that depend on it) is left untouched - and those
colleges are deleted again by the module teardown below, so repeated runs
do not leak tenants, logins or duplicate custom roles into the database.
"""

import uuid

import pytest
from fastapi.testclient import TestClient

from app.core.database import SessionLocal
from app.core.deps import PASSWORD_CHANGE_DETAIL
from app.core.security import hash_password
from app.main import app
from app.models.college import College
from app.models.permission import Permission
from app.models.rbac import AuditLog, LoginHistory, RolePermissionOverride
from app.models.role import Role
from app.models.teacher import Teacher
from app.models.user import User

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


def _role_id(db, name: str) -> int:
    role = db.query(Role).filter(Role.name == name, Role.college_id.is_(None)).first()
    assert role is not None, f"built-in role {name!r} missing"
    return role.id


@pytest.fixture(scope="module")
def env(client) -> dict:
    """Two throwaway colleges, each with an Admin, plus a custom role each."""
    db = SessionLocal()
    tag = uuid.uuid4().hex[:8]
    admin_role_id = _role_id(db, "Admin")
    teacher_role_id = _role_id(db, "Teacher")
    student_role_id = _role_id(db, "Student")

    def _make_college(prefix: str) -> tuple[College, User]:
        college = College(
            name=f"RBAC {prefix} {tag}",
            code=f"{prefix}{tag[:6]}",
            campus_code=None,
            is_active=True,
        )
        db.add(college)
        db.flush()
        username = f"{prefix.lower()}{tag[:6]}"
        admin = User(
            email=f"{username}@rbac.edu",
            username=username,
            password_hash=hash_password("rbac123"),
            first_name="RBAC",
            last_name=f"{prefix}",
            is_active=True,
            college_id=college.id,
            role_id=admin_role_id,
        )
        db.add(admin)
        db.flush()
        return college, admin

    college_a, admin_a = _make_college("Alpha")
    college_b, admin_b = _make_college("Beta")

    # Same custom role NAME in both tenants - uniqueness is per college.
    from app.schemas.role import RoleCreate

    from app.crud.role import create_role

    perm = db.query(Permission).filter(Permission.codename == "view_student").first()
    assert perm is not None
    custom_a = create_role(db, RoleCreate(name="HR Manager", description="A", permission_ids=[perm.id]),
                           college_id=college_a.id)
    custom_b = create_role(db, RoleCreate(name="HR Manager", description="B", permission_ids=[perm.id]),
                           college_id=college_b.id)
    # Snapshot plain values before closing: ORM attributes expire on commit
    # and would need a live session to reload.
    snapshot = {
        "tag": tag,
        "college_a": college_a.id,
        "college_b": college_b.id,
        "admin_a": admin_a.username,
        "admin_b": admin_b.username,
        "custom_a": custom_a.id,
        "custom_b": custom_b.id,
        "teacher_role": teacher_role_id,
        "student_role": student_role_id,
        "admin_role": admin_role_id,
    }
    admin_a_password = "rbac123"
    admin_b_password = "rbac123"
    db.close()

    snapshot["headers_a"] = _login(client, snapshot["admin_a"], admin_a_password)
    snapshot["headers_b"] = _login(client, snapshot["admin_b"], admin_b_password)
    return snapshot


@pytest.fixture(scope="module", autouse=True)
def _cleanup_throwaway_tenants(env):
    """Delete the two throwaway colleges (and everything hanging off them)
    once the module is done.

    Without this, every pytest run leaks a tenant, two Admin logins and an
    "HR Manager" custom role into the live database - which is how the real
    UI ended up with 16 duplicate "HR Manager" roles and dead accounts.
    """
    yield
    from sqlalchemy import text

    db = SessionLocal()
    college_ids = [env["college_a"], env["college_b"]]
    cph = ", ".join(str(i) for i in college_ids)
    user_ids = [u.id for u in db.query(User).filter(User.college_id.in_(college_ids)).all()]
    uph = ", ".join(str(i) for i in user_ids) or "NULL"
    role_ids = [r.id for r in db.query(Role).filter(Role.college_id.in_(college_ids)).all()]
    rph = ", ".join(str(i) for i in role_ids) or "NULL"
    statements = [
        f"DELETE FROM audit_logs WHERE college_id IN ({cph}) OR actor_id IN ({uph}) OR subject_id IN ({uph})",
        f"DELETE FROM login_history WHERE college_id IN ({cph}) OR user_id IN ({uph})",
        f"DELETE FROM notifications WHERE user_id IN ({uph})",
        f"DELETE FROM teachers WHERE college_id IN ({cph})",
        f"DELETE FROM students WHERE college_id IN ({cph}) OR user_id IN ({uph})",
        f"DELETE FROM families WHERE college_id IN ({cph}) OR user_id IN ({uph})",
        f"DELETE FROM parents WHERE college_id IN ({cph}) OR user_id IN ({uph})",
        f"DELETE FROM user_roles WHERE user_id IN ({uph}) OR role_id IN ({rph})",
        f"DELETE FROM role_permission_overrides WHERE college_id IN ({cph}) OR role_id IN ({rph})",
        f"DELETE FROM role_permissions WHERE role_id IN ({rph})",
        f"DELETE FROM departments WHERE college_id IN ({cph})",
        f"DELETE FROM users WHERE college_id IN ({cph})",
        f"DELETE FROM roles WHERE college_id IN ({cph})",
        f"DELETE FROM colleges WHERE id IN ({cph})",
    ]
    try:
        for statement in statements:
            db.execute(text(statement))
        db.commit()
    finally:
        db.close()


@pytest.fixture(scope="module")
def staff_account(client, env) -> dict:
    """A staff login + staff record created in one step by College A's admin."""
    headers = env["headers_a"]
    emp_id = f"RB{env['tag'][:6]}"
    response = client.post(
        f"{BASE}/users/",
        headers=headers,
        json={
            "email": f"muhammad.{env['tag']}@staff.edu",
            "username": f"staff{env['tag'][:6]}",
            "first_name": "Muhammad",
            "last_name": "Ali",
            "phone": "03001234567",
            "password": "",  # server generates the temporary password
            "role_ids": [env["teacher_role"]],
            "create_staff_record": True,
            "employee_id": emp_id,
            "designation": "Senior Lecturer",
        },
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["temporary_password"], "a temporary password must be returned once"
    assert body["must_change_password"] is True
    assert body["staff"] is not None and body["staff"]["employee_id"] == emp_id
    assert body["staff"]["designation"] == "Senior Lecturer"
    assert body["roles"] and body["roles"][0]["name"] == "Teacher"
    return body


# --- 1. temporary password lock ---------------------------------------------

def test_temp_password_locks_data_until_changed(client, staff_account):
    temp = staff_account["temporary_password"]
    username = staff_account["username"]

    # Login works with the temporary password...
    headers = _login(client, username, temp)

    # .../auth/me answers (the frontend needs it to show the change screen)...
    me = client.get(f"{BASE}/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["must_change_password"] is True

    # ...but every data endpoint is locked with the forced-change message.
    locked = client.get(f"{BASE}/users/", headers=headers)
    assert locked.status_code == 403
    assert locked.json()["detail"] == PASSWORD_CHANGE_DETAIL

    # Changing the password (old = temporary) clears the lock.
    change = client.post(
        f"{BASE}/auth/change-password",
        headers=headers,
        json={"old_password": temp, "new_password": "BrandNewPass123"},
    )
    assert change.status_code == 200, change.text

    after = client.get(f"{BASE}/users/", headers=headers)
    assert after.status_code == 403  # Teacher role has no view_user...
    # ...but a Teacher-permitted endpoint now answers instead of the lock.
    subjects = client.get(f"{BASE}/subjects/", headers=headers)
    assert subjects.status_code == 200, subjects.text
    me_again = client.get(f"{BASE}/auth/me", headers=headers)
    assert me_again.json()["must_change_password"] is False


def test_wrong_current_password_is_refused(client, staff_account):
    # Fresh login with the (now changed) password is refused with the old one.
    username = staff_account["username"]
    response = client.post(
        f"{BASE}/auth/login", json={"username": username, "password": "definitely-wrong"}
    )
    assert response.status_code == 401


# --- 2. multi-role union -----------------------------------------------------

def test_multi_role_user_gets_union_of_permissions(client, env):
    db = SessionLocal()
    tag = env["tag"]
    username = f"multi{tag[:6]}"
    # Teacher (primary) + the college's custom HR Manager role.
    perm = db.query(Permission).filter(Permission.codename == "view_student").first()
    user = User(
        email=f"{username}@rbac.edu",
        username=username,
        password_hash=hash_password("multi123"),
        first_name="Multi",
        last_name="Role",
        is_active=True,
        college_id=env["college_a"],
        role_id=env["teacher_role"],
    )
    db.add(user)
    db.flush()
    from app.crud.user import sync_user_roles

    sync_user_roles(db, user, [env["teacher_role"], env["custom_a"]])
    db.commit()
    db.close()

    headers = _login(client, username, "multi123")
    me = client.get(f"{BASE}/auth/me", headers=headers).json()
    role_names = [r["name"] for r in me["roles"]]
    assert role_names == ["Teacher", "HR Manager"], "primary role first, extras after"
    assert me["role"]["name"] == "Teacher"
    perm_codes = {p["codename"] for p in me["permissions"]}
    # Union: Teacher's grants (view_class, ...) + HR Manager's view_student.
    assert "view_class" in perm_codes
    assert "view_student" in perm_codes

    # The user's staff record (if any) and roles survive a PATCH that only
    # touches the primary role pointer.
    response = client.patch(
        f"{BASE}/users/{me['id']}", headers=env["headers_a"], json={"phone": "03009999999"}
    )
    assert response.status_code == 200, response.text
    assert [r["name"] for r in response.json()["roles"]] == ["Teacher", "HR Manager"]


# --- 3. tenant isolation -----------------------------------------------------

def test_college_cannot_see_or_assign_other_colleges_roles(client, env):
    headers_a = env["headers_a"]

    # College A's role list: built-ins + own custom, never College B's.
    roles = client.get(f"{BASE}/roles/", headers=headers_a).json()
    ids = {r["id"] for r in roles}
    assert env["custom_a"] in ids
    assert env["custom_b"] not in ids, "another tenant's custom role leaked"

    # Fetching it directly is a 403.
    direct = client.get(f"{BASE}/roles/{env['custom_b']}", headers=headers_a)
    assert direct.status_code == 403

    # Assigning it to a new account is a 400/403, never a silent success.
    create = client.post(
        f"{BASE}/users/",
        headers=headers_a,
        json={
            "email": f"cross{env['tag']}@rbac.edu",
            "username": f"cross{env['tag'][:6]}",
            "first_name": "Cross",
            "last_name": "Tenant",
            "password": "CrossPass123",
            "role_ids": [env["custom_b"]],
        },
    )
    assert create.status_code == 403, create.text

    # Same custom NAME is fine in the other tenant (B still owns its own).
    roles_b = client.get(f"{BASE}/roles/", headers=env["headers_b"]).json()
    assert env["custom_b"] in {r["id"] for r in roles_b}
    assert env["custom_a"] not in {r["id"] for r in roles_b}


def test_college_admin_cannot_grant_superadmin(client, env):
    response = client.post(
        f"{BASE}/users/",
        headers=env["headers_a"],
        json={
            "email": f"sneaky{env['tag']}@rbac.edu",
            "username": f"sneaky{env['tag'][:6]}",
            "first_name": "Sneaky",
            "last_name": "Admin",
            "password": "SneakyPass123",
            "is_superuser": True,
        },
    )
    assert response.status_code == 403, response.text


def test_builtin_roles_are_read_only(client, env):
    headers = env["headers_a"]
    rename = client.patch(
        f"{BASE}/roles/{env['teacher_role']}", headers=headers, json={"name": "Teaching Staff"}
    )
    assert rename.status_code == 400
    delete = client.delete(f"{BASE}/roles/{env['teacher_role']}", headers=headers)
    assert delete.status_code == 400


# --- 4. per-college override -------------------------------------------------

def test_permission_override_does_not_leak_to_other_tenant(client, env):
    db = SessionLocal()
    # Teacher's global grant, for comparison.
    teacher_role = db.query(Role).filter(Role.id == env["teacher_role"]).first()
    global_ids = {p.id for p in teacher_role.permissions}
    view_student = db.query(Permission).filter(Permission.codename == "view_student").first()
    view_class = db.query(Permission).filter(Permission.codename == "view_class").first()
    assert view_student.id in global_ids and view_class.id in global_ids
    db.close()

    # College A strips Teacher down to view_student only.
    put = client.put(
        f"{BASE}/roles/{env['teacher_role']}/permissions",
        headers=env["headers_a"],
        json={"permission_ids": [view_student.id]},
    )
    assert put.status_code == 200, put.text
    assert put.json()["is_overridden"] is True

    # College A's own role list now shows the reduced set...
    roles_a = client.get(f"{BASE}/roles/", headers=env["headers_a"]).json()
    teacher_a = next(r for r in roles_a if r["id"] == env["teacher_role"])
    assert {p["codename"] for p in teacher_a["permissions"]} == {"view_student"}
    assert teacher_a["is_overridden"] is True

    # ...while College B (and the platform view) still sees the global grant.
    roles_b = client.get(f"{BASE}/roles/", headers=env["headers_b"]).json()
    teacher_b = next(r for r in roles_b if r["id"] == env["teacher_role"])
    assert {p["codename"] for p in teacher_b["permissions"]} == {
        p.codename for p in teacher_role.permissions
    }
    assert teacher_b["is_overridden"] is False

    # And a Teacher login in College A really is restricted by the override.
    db = SessionLocal()
    username = f"tchr{env['tag'][:6]}"
    user = User(
        email=f"{username}@rbac.edu",
        username=username,
        password_hash=hash_password("teacher123"),
        first_name="Reduced",
        last_name="Teacher",
        is_active=True,
        college_id=env["college_a"],
        role_id=env["teacher_role"],
    )
    db.add(user)
    db.commit()
    db.close()

    headers = _login(client, username, "teacher123")
    me = client.get(f"{BASE}/auth/me", headers=headers).json()
    assert {p["codename"] for p in me["permissions"]} == {"view_student"}
    # view_class is gone -> the classes endpoint now refuses.
    denied = client.get(f"{BASE}/classes/", headers=headers)
    assert denied.status_code == 403

    # Restoring the global set clears the override row entirely.
    db = SessionLocal()
    row = (
        db.query(RolePermissionOverride)
        .filter(
            RolePermissionOverride.college_id == env["college_a"],
            RolePermissionOverride.role_id == env["teacher_role"],
        )
        .first()
    )
    db.close()
    assert row is not None

    restore = client.put(
        f"{BASE}/roles/{env['teacher_role']}/permissions",
        headers=env["headers_a"],
        json={"permission_ids": sorted(global_ids)},
    )
    assert restore.status_code == 200
    assert restore.json()["is_overridden"] is False
    db = SessionLocal()
    row = (
        db.query(RolePermissionOverride)
        .filter(
            RolePermissionOverride.college_id == env["college_a"],
            RolePermissionOverride.role_id == env["teacher_role"],
        )
        .first()
    )
    db.close()
    assert row is None, "restoring the global set must delete the override"


# --- 5. audit + login history ------------------------------------------------

def test_account_actions_are_audited(client, env, staff_account):
    headers = env["headers_a"]
    logs = client.get(f"{BASE}/audit-logs/", headers=headers).json()
    actions = {log["action"] for log in logs}
    assert "user.create" in actions
    create_log = next(log for log in logs if log["action"] == "user.create")
    assert create_log["subject_id"] == staff_account["id"]
    assert create_log["actor_name"]

    # Deactivation is audited too (see next test's flow, run explicitly here).
    response = client.patch(
        f"{BASE}/users/{staff_account['id']}", headers=headers, json={"is_active": False}
    )
    assert response.status_code == 200
    logs = client.get(f"{BASE}/audit-logs/", headers=headers).json()
    assert any(log["action"] == "user.deactivate" for log in logs)

    # Password reset writes its own audit row and returns the password once.
    reset = client.post(f"{BASE}/users/{staff_account['id']}/password", headers=headers)
    assert reset.status_code == 200, reset.text
    body = reset.json()
    assert body["password"] and body["username"] == staff_account["username"]
    # The reset issued a NEW temporary password - keep the fixture honest so
    # later tests log in with the current credential.
    staff_account["temporary_password"] = body["password"]
    logs = client.get(f"{BASE}/audit-logs/", headers=headers).json()
    assert any(log["action"] == "user.password_reset" for log in logs)

    # Restore the account for later runs inside this module.
    client.patch(f"{BASE}/users/{staff_account['id']}", headers=headers, json={"is_active": True})

    # College B never sees College A's audit rows.
    logs_b = client.get(f"{BASE}/audit-logs/", headers=env["headers_b"]).json()
    assert all(log["college_id"] == env["college_b"] for log in logs_b)


def test_login_history_records_success_and_failure(client, env, staff_account):
    username = staff_account["username"]
    # One failure (wrong password) + one success.
    client.post(f"{BASE}/auth/login", json={"username": username, "password": "nope"})
    _login(client, username, staff_account["temporary_password"])

    logs = client.get(f"{BASE}/login-history/", headers=env["headers_a"]).json()
    rows = [log for log in logs if log["username"] == username]
    assert any(not log["success"] for log in rows), "failed attempt must be recorded"
    assert any(log["success"] for log in rows), "successful login must be recorded"

    # Filter to failures only.
    failures = client.get(
        f"{BASE}/login-history/?success=false", headers=env["headers_a"]
    ).json()
    assert all(not log["success"] for log in failures)

    # College B cannot read College A's sign-ins.
    logs_b = client.get(f"{BASE}/login-history/", headers=env["headers_b"]).json()
    assert all(log["college_id"] == env["college_b"] for log in logs_b)


# --- 6. deactivation is immediate -------------------------------------------

def test_deactivation_kills_the_session_immediately(client, env):
    db = SessionLocal()
    tag = env["tag"]
    username = f"temp{tag[:6]}"
    user = User(
        email=f"{username}@rbac.edu",
        username=username,
        password_hash=hash_password("temp1234"),
        first_name="Temp",
        last_name="Staff",
        is_active=True,
        college_id=env["college_a"],
        role_id=env["teacher_role"],
    )
    db.add(user)
    db.commit()
    db.close()

    headers = _login(client, username, "temp1234")
    assert client.get(f"{BASE}/auth/me", headers=headers).status_code == 200

    # Admin deactivates - no session cleanup, just the row flip.
    db = SessionLocal()
    target = db.query(User).filter(User.username == username).first()
    target_id = target.id
    db.close()
    response = client.patch(f"{BASE}/users/{target_id}", headers=env["headers_a"],
                            json={"is_active": False})
    assert response.status_code == 200
    assert response.json()["is_active"] is False

    # The very next request with the SAME token is refused.
    blocked = client.get(f"{BASE}/auth/me", headers=headers)
    assert blocked.status_code == 401

    # And a fresh login is refused too.
    refused = client.post(f"{BASE}/auth/login", json={"username": username, "password": "temp1234"})
    assert refused.status_code == 403

    # Reactivation restores access on the original token (row check passes).
    client.patch(f"{BASE}/users/{target_id}", headers=env["headers_a"], json={"is_active": True})
    assert client.get(f"{BASE}/auth/me", headers=headers).status_code == 200


# --- staff record + role management extras -----------------------------------

def test_staff_record_is_linked_to_the_login(client, env, staff_account):
    db = SessionLocal()
    teacher = (
        db.query(Teacher)
        .filter(Teacher.college_id == env["college_a"], Teacher.employee_id == staff_account["staff"]["employee_id"])
        .first()
    )
    assert teacher is not None, "staff record must be created with the login"
    assert teacher.user_id == staff_account["id"]
    assert teacher.designation == "Senior Lecturer"
    db.close()


def test_custom_role_crud_and_user_count(client, env):
    headers = env["headers_a"]
    # Rename + re-permission the custom role.
    perm = None
    db = SessionLocal()
    perm = db.query(Permission).filter(Permission.codename == "view_notice").first()
    db.close()
    update = client.patch(
        f"{BASE}/roles/{env['custom_a']}",
        headers=headers,
        json={"name": "HR Manager", "description": "People ops", "permission_ids": [perm.id]},
    )
    assert update.status_code == 200, update.text
    assert {p["codename"] for p in update.json()["permissions"]} == {"view_notice"}
    assert update.json()["is_system"] is False

    # user_count reflects assignments (the multi-role user holds it).
    roles = client.get(f"{BASE}/roles/", headers=headers).json()
    custom = next(r for r in roles if r["id"] == env["custom_a"])
    assert custom["user_count"] >= 1

    # A role still assigned to users cannot be deleted.
    blocked = client.delete(f"{BASE}/roles/{env['custom_a']}", headers=headers)
    assert blocked.status_code == 400


def test_custom_role_delete_succeeds_when_unassigned(client, env):
    """Deletion must not trip SQLAlchemy's association-row bookkeeping
    (StaleDataError on role_permissions) - regression for a 500 here."""
    headers = env["headers_a"]
    created = client.post(
        f"{BASE}/roles/",
        headers=headers,
        json={"name": f"Temp Role {env['tag'][:4]}", "description": "to delete", "permission_ids": []},
    )
    assert created.status_code == 201, created.text
    role_id = created.json()["id"]

    # Assign it to nobody, then delete - clean 200.
    deleted = client.delete(f"{BASE}/roles/{role_id}", headers=headers)
    assert deleted.status_code == 200, deleted.text

    # And it is gone (404 for everyone).
    gone = client.get(f"{BASE}/roles/{role_id}", headers=headers)
    assert gone.status_code == 404

    # Platform superadmin CAN see every tenant's roles.
    platform = _login(client, "platform", "platform123")
    roles_p = client.get(f"{BASE}/roles/", headers=platform).json()
    ids = {r["id"] for r in roles_p}
    assert env["custom_a"] in ids and env["custom_b"] in ids


def test_deleted_login_frees_the_employee_id_for_reuse(client, env):
    """Deleting a login must not strand its employee ID.

    The staff row survives with user_id NULL (FK ondelete=SET NULL), so the
    next account created with that employee ID must re-link to the SAME
    person instead of answering 'Employee ID already exists' forever -
    regression for a real create-after-delete failure.
    """
    headers = env["headers_a"]
    tag = env["tag"][:6]
    employee_id = f"RU{tag}"
    payload = {
        "email": f"reuse.{tag}@staff.edu",
        "username": f"reuse{tag}",
        "first_name": "Re",
        "last_name": "Use",
        "role_ids": [env["teacher_role"]],
        "is_active": True,
        "password": "",
        "create_staff_record": True,
        "employee_id": employee_id,
        "designation": "Lecturer",
    }

    created = client.post(f"{BASE}/users/", headers=headers, json=payload)
    assert created.status_code == 201, created.text
    first_id = created.json()["id"]
    assert created.json()["staff"]["employee_id"] == employee_id

    deleted = client.delete(f"{BASE}/users/{first_id}", headers=headers)
    assert deleted.status_code == 200, deleted.text

    # The employee ID is free again: a second account must be creatable and
    # must point at the SAME staff row (history preserved, no duplicate person).
    again = client.post(
        f"{BASE}/users/",
        headers=headers,
        json={**payload, "email": f"reuse2.{tag}@staff.edu", "username": f"reuse2{tag}"},
    )
    assert again.status_code == 201, again.text
    second_id = again.json()["id"]
    assert again.json()["staff"]["employee_id"] == employee_id

    db = SessionLocal()
    rows = (
        db.query(Teacher)
        .filter(Teacher.college_id == env["college_a"], Teacher.employee_id == employee_id)
        .all()
    )
    assert len(rows) == 1, "re-creating must not duplicate the staff record"
    assert rows[0].user_id == second_id
    assert rows[0].designation == "Lecturer"
    db.close()

    # An employee row that ALREADY has a live login is still protected.
    clash = client.post(
        f"{BASE}/users/",
        headers=headers,
        json={**payload, "email": f"clash.{tag}@staff.edu", "username": f"clash{tag}"},
    )
    assert clash.status_code == 400
    assert "Employee ID already exists" in clash.text

    client.delete(f"{BASE}/users/{second_id}", headers=headers)


def test_admin_can_add_change_and_take_back_roles(client, env):
    """PATCH /users/{id} with `role_ids` is how an account is managed AFTER
    creation: take a role back, add another, promote another to primary.

    The person's effective permissions must follow immediately (union of the
    current set), the change must be audited, and another tenant's custom role
    must stay unassignable.
    """
    from app.crud.role import create_role
    from app.schemas.role import RoleCreate

    headers = env["headers_a"]
    tag = env["tag"][:6]

    # A custom role carrying a permission the built-in roles do NOT grant, so
    # we can prove the union really shrinks when that role is taken back.
    db = SessionLocal()
    perm = db.query(Permission).filter(Permission.codename == "view_loginhistory").first()
    assert perm is not None, "seed must register the Admin-only login-history permission"
    gated = create_role(
        db,
        RoleCreate(name=f"Gate {tag}", description="login history only", permission_ids=[perm.id]),
        college_id=env["college_a"],
    )
    gated_id = gated.id  # snapshot before closing (expire_on_commit)
    db.close()

    created = client.post(
        f"{BASE}/users/",
        headers=headers,
        json={
            "email": f"roles.{tag}@staff.edu",
            "username": f"roles{tag}",
            "first_name": "Role",
            "last_name": "Tester",
            "role_ids": [env["teacher_role"], gated_id],
            "is_active": True,
            "password": "",
        },
    )
    assert created.status_code == 201, created.text
    body = created.json()
    user_id = body["id"]
    assert body["role_id"] == env["teacher_role"]  # primary = first entry
    assert {r["id"] for r in body["roles"]} == {env["teacher_role"], gated_id}

    target = _login(client, f"roles{tag}", body["temporary_password"])
    me = client.get(f"{BASE}/auth/me", headers=target).json()
    assert "view_loginhistory" in {p["codename"] for p in me["permissions"]}

    # 1) TAKE a role back -> its permission disappears from the next request.
    taken = client.patch(
        f"{BASE}/users/{user_id}", headers=headers, json={"role_ids": [env["teacher_role"]]}
    )
    assert taken.status_code == 200, taken.text
    assert [r["id"] for r in taken.json()["roles"]] == [env["teacher_role"]]
    me = client.get(f"{BASE}/auth/me", headers=target).json()
    assert "view_loginhistory" not in {p["codename"] for p in me["permissions"]}, (
        "a removed role must stop granting permissions immediately"
    )

    # 2) ADD a role and promote it: first entry becomes the primary portal.
    added = client.patch(
        f"{BASE}/users/{user_id}",
        headers=headers,
        json={"role_ids": [env["student_role"], env["teacher_role"]]},
    )
    assert added.status_code == 200, added.text
    assert added.json()["role_id"] == env["student_role"]
    assert {r["id"] for r in added.json()["roles"]} == {env["student_role"], env["teacher_role"]}
    me = client.get(f"{BASE}/auth/me", headers=target).json()
    assert me["role"]["id"] == env["student_role"], "primary role drives the portal"
    assert {r["id"] for r in me["roles"]} == {env["student_role"], env["teacher_role"]}

    # 3) Another tenant's custom role can NEVER be handed out (403) ...
    cross = client.patch(
        f"{BASE}/users/{user_id}",
        headers=headers,
        json={"role_ids": [env["teacher_role"], env["custom_b"]]},
    )
    assert cross.status_code == 403, cross.text
    # ... and the refused attempt changed nothing.
    after = client.get(f"{BASE}/users/{user_id}", headers=headers).json()
    assert {r["id"] for r in after["roles"]} == {env["student_role"], env["teacher_role"]}

    # 4) The role change is in the audit trail.
    logs = client.get(f"{BASE}/audit-logs/?limit=20", headers=headers).json()
    assert any(
        log["action"] == "user.update" and f"Account 'roles{tag}'" in (log["detail"] or "")
        for log in logs
    ), "role change must be audited"

    client.delete(f"{BASE}/users/{user_id}", headers=headers)
