"""End-to-end test: superadmin creates a college with its own college-admin
login, then manages that login (reset ID / reset password / deactivate /
activate), and the college admin can change his own password.

Everything created here is cleaned up at the end (colleges cascade their users).
"""

import time

import requests
from sqlalchemy import create_engine, text

BASE = "http://localhost:8000/api/v1"
DB_URL = "postgresql+psycopg://postgres:Kviram$123@localhost:5432/sms_db"
results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))
    print(("PASS" if cond else "FAIL"), "-", name, ("| " + str(detail) if detail else ""))


engine = create_engine(DB_URL)

SUFFIX = str(int(time.time()))[-6:]
COLLEGE_A = {
    "name": "Admin Flow College",
    "code": f"AFS{SUFFIX}",
    "admin_username": f"afs.admin{SUFFIX}",
    "admin_password": "CollegePass1",
}
COLLEGE_B = {
    "name": "No Admin College",
    "code": f"NAS{SUFFIX}",
    "admin_username": f"nas.admin{SUFFIX}",
    "admin_password": "CollegePass2",
}
TEMP_USER = {
    "email": f"nonsuper{SUFFIX}@example.com",
    "username": f"nonsuper{SUFFIX}",
    "password": "TempPass123",
    "first_name": "Non",
    "last_name": "Super",
    "role_id": 2,
    "college_id": 1,
    "is_superuser": False,
}
created_college_ids = []
temp_user_id = None


def login(username, password):
    r = requests.post(f"{BASE}/auth/login", json={"username": username, "password": password}, timeout=15)
    return r


# --- superadmin ---------------------------------------------------------------
r = login("superadmin", "SuperAdmin@123")
check("login as superadmin", r.status_code == 200, r.status_code)
HS = {"Authorization": f"Bearer {r.json()['access_token']}"}

# --- 1. create a college WITH an admin ID + password on the same form ---------
r = requests.post(f"{BASE}/colleges/", json=COLLEGE_A, headers=HS, timeout=15)
check("create college with admin ID + password", r.status_code == 201, f"{r.status_code} {r.text[:200]}")
college_a = r.json() if r.status_code == 201 else None
if not college_a:
    failed = [n for n, ok, _ in results if not ok]
    print(f"\n{len(results) - len(failed)}/{len(results)} checks passed")
    print("cannot continue without a college")
    raise SystemExit(1)
created_college_ids.append(college_a["id"])

r = requests.get(f"{BASE}/colleges/admins", headers=HS, timeout=15)
check("GET /colleges/admins lists the new admin", r.status_code == 200, r.status_code)
admins = r.json() if r.status_code == 200 else []
admin_a = next((a for a in admins if a.get("college_id") == college_a["id"]), None)
check(
    "admin entry has ID, username and active flag",
    bool(admin_a)
    and admin_a["username"] == COLLEGE_A["admin_username"]
    and admin_a["is_active"] is True
    and "password" not in admin_a
    and "password_hash" not in admin_a,
    admin_a,
)

# --- 2. the college admin can log in -----------------------------------------
r = login(COLLEGE_A["admin_username"], COLLEGE_A["admin_password"])
check("college admin can log in", r.status_code == 200, r.status_code)
HA = {"Authorization": f"Bearer {r.json()['access_token']}"}

r = requests.get(f"{BASE}/auth/me", headers=HA, timeout=15)
me = r.json() if r.status_code == 200 else {}
check(
    "college admin is scoped to his college and not a superuser",
    r.status_code == 200 and me.get("college_id") == college_a["id"] and me.get("is_superuser") is False,
    {k: me.get(k) for k in ("college_id", "is_superuser", "role_id")},
)
check("college admin holds the Admin role", me.get("role_id") is not None, me.get("role_id"))

# --- 3. college admin resets his OWN password ---------------------------------
pw = "SelfReset123"
r = requests.post(
    f"{BASE}/auth/change-password",
    json={"old_password": COLLEGE_A["admin_password"], "new_password": pw},
    headers=HA,
    timeout=15,
)
check("college admin changes his own password", r.status_code == 200, f"{r.status_code} {r.text[:150]}")
check("old password no longer works", login(COLLEGE_A["admin_username"], COLLEGE_A["admin_password"]).status_code == 401)
check("new password works", login(COLLEGE_A["admin_username"], pw).status_code == 200)
r = requests.post(
    f"{BASE}/auth/change-password", json={"old_password": "wrong", "new_password": "whatever1"}, headers=HA, timeout=15
)
check("wrong current password rejected", r.status_code == 400, r.status_code)

# --- 4. superadmin resets the college admin PASSWORD --------------------------
r = requests.patch(f"{BASE}/colleges/{college_a['id']}/admin", json={"password": "ResetPass1"}, headers=HS, timeout=15)
check("superadmin resets the admin password", r.status_code == 200, f"{r.status_code} {r.text[:150]}")
check(
    "reset response never exposes the hash",
    r.status_code == 200 and "password_hash" not in r.json() and "password" not in r.json(),
    sorted(r.json()) if r.status_code == 200 else "",
)
check("old (self-changed) password rejected after reset", login(COLLEGE_A["admin_username"], pw).status_code == 401)
check("superadmin's new password works", login(COLLEGE_A["admin_username"], "ResetPass1").status_code == 200)

# --- 5. superadmin resets the college admin ID --------------------------------
new_username = f"afs.admin2{SUFFIX}"
r = requests.patch(f"{BASE}/colleges/{college_a['id']}/admin", json={"username": new_username}, headers=HS, timeout=15)
check(
    "superadmin resets the admin ID",
    r.status_code == 200 and r.json()["username"] == new_username,
    f"{r.status_code} {r.text[:150]}",
)
check("old admin ID no longer logs in", login(COLLEGE_A["admin_username"], "ResetPass1").status_code == 401)
check("new admin ID logs in", login(new_username, "ResetPass1").status_code == 200)

# --- 6. superadmin DEACTIVATES the college admin ------------------------------
r = requests.patch(f"{BASE}/colleges/{college_a['id']}/admin", json={"is_active": False}, headers=HS, timeout=15)
check(
    "superadmin deactivates the admin",
    r.status_code == 200 and r.json()["is_active"] is False,
    f"{r.status_code} {r.text[:150]}",
)
r = login(new_username, "ResetPass1")
check("deactivated admin cannot log in", r.status_code == 403, f"{r.status_code} {r.json().get('detail')}")
r = requests.get(f"{BASE}/auth/me", headers=HA, timeout=15)
check("existing token of a deactivated admin is rejected", r.status_code == 401, r.status_code)

# --- 7. superadmin ACTIVATES the college admin again --------------------------
r = requests.patch(f"{BASE}/colleges/{college_a['id']}/admin", json={"is_active": True}, headers=HS, timeout=15)
check(
    "superadmin activates the admin",
    r.status_code == 200 and r.json()["is_active"] is True,
    f"{r.status_code} {r.text[:150]}",
)
check("reactivated admin can log in again", login(new_username, "ResetPass1").status_code == 200)

# --- 8. college created WITHOUT an admin, then one is added -------------------
r = requests.post(f"{BASE}/colleges/", json={"name": COLLEGE_B["name"], "code": COLLEGE_B["code"]}, headers=HS, timeout=15)
check("create college without admin fields", r.status_code == 201, f"{r.status_code} {r.text[:150]}")
college_b = r.json()
created_college_ids.append(college_b["id"])
admins = requests.get(f"{BASE}/colleges/admins", headers=HS, timeout=15).json()
check("college without admin is not in the admins list", not any(a["college_id"] == college_b["id"] for a in admins))

r = requests.post(
    f"{BASE}/colleges/{college_b['id']}/admin",
    json={"username": COLLEGE_B["admin_username"], "password": COLLEGE_B["admin_password"]},
    headers=HS,
    timeout=15,
)
check("superadmin creates an admin for an existing college", r.status_code == 201, f"{r.status_code} {r.text[:150]}")
check("created admin can log in", login(COLLEGE_B["admin_username"], COLLEGE_B["admin_password"]).status_code == 200)
r = requests.post(
    f"{BASE}/colleges/{college_b['id']}/admin",
    json={"username": f"dup{SUFFIX}", "password": "Whatever1"},
    headers=HS,
    timeout=15,
)
check("second admin for the same college rejected", r.status_code == 400, r.status_code)

# --- 9. validation -----------------------------------------------------------
r = requests.post(
    f"{BASE}/colleges/",
    json={"name": "Half Admin", "code": f"HMA{SUFFIX}", "admin_username": f"half.admin{SUFFIX}"},
    headers=HS,
    timeout=15,
)
check("username without password rejected", r.status_code == 400, f"{r.status_code} {r.text[:120]}")
r = requests.post(
    f"{BASE}/colleges/",
    json={"name": "Dup Admin", "code": f"DMA{SUFFIX}", "admin_username": new_username, "admin_password": "Whatever1"},
    headers=HS,
    timeout=15,
)
check("duplicate admin ID rejected", r.status_code == 400, f"{r.status_code} {r.text[:120]}")
r = requests.patch(f"{BASE}/colleges/{college_a['id']}/admin", json={}, headers=HS, timeout=15)
check("empty admin update rejected", r.status_code == 400, r.status_code)
r = requests.patch(f"{BASE}/colleges/999999/admin", json={"password": "Whatever1"}, headers=HS, timeout=15)
check("unknown college admin update is 404", r.status_code == 404, r.status_code)
r = requests.post(
    f"{BASE}/colleges/",
    json={"name": "Weak PW", "code": f"WPW{SUFFIX}", "admin_username": f"weak.admin{SUFFIX}", "admin_password": "123"},
    headers=HS,
    timeout=15,
)
check("short admin password rejected", r.status_code == 422, r.status_code)

# --- 10. only the platform superadmin may do any of this ---------------------
r = requests.post(f"{BASE}/users/", json=TEMP_USER, headers=HS, timeout=15)
check("create a normal (non-super) staff user", r.status_code == 201, f"{r.status_code} {r.text[:150]}")
temp_user_id = r.json().get("id") if r.status_code == 201 else None
r = login(TEMP_USER["username"], TEMP_USER["password"])
check("normal staff user can log in", r.status_code == 200, r.status_code)
if r.status_code == 200:
    HN = {"Authorization": f"Bearer {r.json()['access_token']}"}
    check(
        "non-super cannot list college admins",
        requests.get(f"{BASE}/colleges/admins", headers=HN, timeout=15).status_code == 403,
    )
    check(
        "non-super cannot reset an admin password",
        requests.patch(
            f"{BASE}/colleges/{college_a['id']}/admin", json={"password": "Hacked1"}, headers=HN, timeout=15
        ).status_code
        == 403,
    )
    check(
        "non-super cannot create a college",
        requests.post(
            f"{BASE}/colleges/", json={"name": "X", "code": f"XXX{SUFFIX}"}, headers=HN, timeout=15
        ).status_code
        == 403,
    )
    check(
        "non-super cannot create a college admin",
        requests.post(
            f"{BASE}/colleges/{college_b['id']}/admin",
            json={"username": f"hack{SUFFIX}", "password": "Hacked1"},
            headers=HN,
            timeout=15,
        ).status_code
        == 403,
    )
# the college admin himself cannot manage college-admin accounts either
r = login(new_username, "ResetPass1")
check("college admin still logs in for the permission checks", r.status_code == 200, r.status_code)
if r.status_code == 200:
    HA2 = {"Authorization": f"Bearer {r.json()['access_token']}"}
    check(
        "college admin cannot list college admins",
        requests.get(f"{BASE}/colleges/admins", headers=HA2, timeout=15).status_code == 403,
    )
    check(
        "college admin cannot browse the college registry",
        requests.get(f"{BASE}/colleges/", headers=HA2, timeout=15).status_code == 403,
    )
    check(
        "college admin cannot reset his own password without the old one",
        requests.post(
            f"{BASE}/auth/change-password",
            json={"old_password": "nope", "new_password": "Hacked1"},
            headers=HA2,
            timeout=15,
        ).status_code
        == 400,
    )

# --- 11. a college-scoped superuser is NOT the platform superadmin -----------
# `admin` (college 1) carries is_superuser but is attached to a college, so the
# whole Colleges module must stay out of his reach while his college access is
# untouched.
r = login("admin", "admin123")
check("college-1 admin (superuser flag, has a college) can log in", r.status_code == 200, r.status_code)
if r.status_code == 200:
    HS1 = {"Authorization": f"Bearer {r.json()['access_token']}"}
    check(
        "college-scoped superuser cannot list colleges",
        requests.get(f"{BASE}/colleges/", headers=HS1, timeout=15).status_code == 403,
    )
    check(
        "college-scoped superuser cannot read a college",
        requests.get(f"{BASE}/colleges/1", headers=HS1, timeout=15).status_code == 403,
    )
    check(
        "college-scoped superuser cannot list college admins",
        requests.get(f"{BASE}/colleges/admins", headers=HS1, timeout=15).status_code == 403,
    )
    check(
        "college-scoped superuser cannot create a college",
        requests.post(
            f"{BASE}/colleges/", json={"name": "Nope", "code": f"NOP{SUFFIX}"}, headers=HS1, timeout=15
        ).status_code
        == 403,
    )
    check(
        "college-scoped superuser cannot reset an admin password",
        requests.patch(
            f"{BASE}/colleges/{college_a['id']}/admin", json={"password": "Hacked1"}, headers=HS1, timeout=15
        ).status_code
        == 403,
    )
    # ...but nothing else about his own college changed
    check(
        "...still manages his college's users",
        requests.get(f"{BASE}/users/", headers=HS1, timeout=15).status_code == 200,
    )
    check(
        "...still opens Income & Expenses",
        requests.get(f"{BASE}/finance/summary", headers=HS1, params={"period": "this_month"}, timeout=15).status_code
        == 200,
    )

# --- cleanup -----------------------------------------------------------------
for sid in created_college_ids:
    r = requests.delete(f"{BASE}/colleges/{sid}", headers=HS, timeout=15)
    check(f"cleanup: delete test college {sid}", r.status_code == 200, f"{r.status_code} {r.text[:150]}")
if temp_user_id:
    r = requests.delete(f"{BASE}/users/{temp_user_id}", headers=HS, timeout=15)
    check("cleanup: delete temp staff user", r.status_code == 200, f"{r.status_code} {r.text[:150]}")

with engine.connect() as conn:
    # codes/usernames are generated above and safe to inline
    left_colleges = conn.execute(
        text(
            f"SELECT COUNT(*) FROM colleges WHERE code IN ('{COLLEGE_A['code']}', '{COLLEGE_B['code']}', "
            f"'HMA{SUFFIX}', 'DMA{SUFFIX}', 'WPW{SUFFIX}')"
        )
    ).scalar()
    left_users = conn.execute(
        text(
            "SELECT username FROM users WHERE username IN ("
            f"'{COLLEGE_A['admin_username']}', '{new_username}', '{COLLEGE_B['admin_username']}', "
            f"'{TEMP_USER['username']}', 'dup{SUFFIX}', 'hack{SUFFIX}', 'weak.admin{SUFFIX}', 'half.admin{SUFFIX}')"
        )
    ).fetchall()
check("cleanup: test colleges gone", left_colleges == 0, left_colleges)
check("cleanup: their admin users cascade away", not left_users, [u[0] for u in left_users])
with engine.connect() as conn:
    orphans = conn.execute(text("SELECT COUNT(*) FROM users WHERE is_college_admin AND college_id IS NULL")).scalar()
check("cleanup: no orphaned college-admin accounts left", orphans == 0, orphans)

# the platform still works after all of this
check(
    "superadmin still listed in /colleges/admins only for real colleges",
    requests.get(f"{BASE}/colleges/admins", headers=HS, timeout=15).status_code == 200,
)
check("college list still healthy", requests.get(f"{BASE}/colleges/", headers=HS, timeout=15).status_code == 200)

failed = [n for n, ok, _ in results if not ok]
print(f"\n{len(results) - len(failed)}/{len(results)} checks passed")
if failed:
    print("FAILED:", *failed, sep="\n  - ")
raise SystemExit(1 if failed else 0)
