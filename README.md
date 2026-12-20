# College Management System (CMS)

A full-stack College Management System with a **FastAPI** backend, **Next.js** frontend, and **PostgreSQL** database.

---

## Table of Contents

- [Prerequisites](#prerequisites)
- [Project Structure](#project-structure)
- [Setup & Installation](#setup--installation)
- [Running the Application](#running-the-application)
- [Android App (APK)](#android-app-apk)
- [Default Login Credentials](#default-login-credentials)
- [Modules & Features](#modules--features)
- [API Documentation](#api-documentation)
- [Role-Based Access Control](#role-based-access-control)

---

## Prerequisites

- **Python 3.12+**
- **Node.js 18+** and npm
- **PostgreSQL** (running locally on port 5432)
- **Git**

---

## Project Structure

```
cms/
  backend/               # FastAPI backend
    app/
      core/              # Config, database, security, dependencies
      models/            # 118 SQLAlchemy ORM tables (department, college, ...)
      schemas/           # 72 Pydantic schema modules
      crud/              # 56 CRUD modules
      api/v1/            # 81 API route files
      services/          # 25 business-logic modules (attendance, award sheets, PDF, etc.)
    alembic/             # Database migrations
    seed.py              # Demo data seeder
    main.py              # Uvicorn entrypoint
    .env                 # Environment variables
  frontend/              # Next.js 16 + React 19 frontend
    src/
      app/               # App Router pages
      components/        # Reusable UI components
      lib/               # API client, auth context, types, utils
```

---

## Setup & Installation

### 1. Database

Create a PostgreSQL database:

```sql
CREATE DATABASE college_db;
```

Update credentials in `backend/.env` if needed:

```
DATABASE_URL=postgresql+psycopg://postgres:<password>@localhost:5432/college_db
ASYNC_DATABASE_URL=postgresql+asyncpg://postgres:<password>@localhost:5432/college_db
```

### 2. Backend

```bash
cd backend

# Create virtual environment
python -m venv .venv

# Activate it
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Seed the database with demo data
python seed.py
```

### 3. Frontend

```bash
cd frontend

# Install dependencies
npm install
```

---

## Running the Application

Start both servers in **separate terminals**:

### Terminal 1 — Backend

```bash
cd backend
python main.py
```

The API runs at `http://localhost:8000`. Swagger docs are at `http://localhost:8000/docs`.

### Terminal 2 — Frontend

```bash
cd frontend
npm run dev
```

The frontend runs at `http://localhost:3000`.

---

## Android App (APK)

The `android/` folder is a plain-Java WebView shell (no AndroidX, package
`com.iftikharviram.college`, minSdk 26 / targetSdk 34) that loads the web app
from the laptop's servers. Both servers must be running first.

### Build

```bash
cd android
# Uses the Gradle distribution already in ~/.gradle/wrapper/dists (gradle 9.8.2)
GRADLE_BIN=$(ls -d ~/.gradle/wrapper/dists/gradle-9.8.2-all/*/gradle-9.8.2/bin/gradle | head -1)
"$GRADLE_BIN" assembleDebug assembleRelease
```

Outputs:

- `android/app/build/outputs/apk/debug/app-debug.apk`
- `android/app/build/outputs/apk/release/app-release.apk`

### Install on a phone (USB debugging enabled)

```bash
adb install -r android/app/build/outputs/apk/debug/app-debug.apk
```

### Connecting the app to the servers

Tap the **⚙ (gear) button** in the app to open the server setup screen, then
pick a mode and press **Open**:

| Mode | Server URL | When to use |
|------|-----------|-------------|
| **USB (localhost)** | `http://localhost:3000` | Cable plugged into the laptop. Requires adb reverse forwards: `adb reverse tcp:3000 tcp:3000` and `adb reverse tcp:8000 tcp:8000` |
| **Wi-Fi** | `http://<laptop-ip>:3000` (e.g. `http://192.168.100.6:3000`) | Phone on the same Wi-Fi as the laptop; no cable needed. The app keeps the screen on while it is open so the connection survives |

The frontend derives the API address from the page URL (port 8000 on the same
host), so only the frontend URL is configured. A `?api_base=` query parameter
overrides it and is persisted for later sessions.

Notes:

- The app renders the real Next.js UI, so dynamic pages work exactly as in a
  browser; logins are stored per server URL (localhost and the LAN address keep
  separate sessions).
- If the page fails to load, the app shows an error screen with **Retry** and
  **Change server** buttons.

---

## Default Login Credentials

| Role         | Username      | Password        | Scope                                             |
|--------------|---------------|-----------------|---------------------------------------------------|
| Platform Super Admin | `platform` | `platform123` | The [platform super admin portal](#platform-super-admin-portal), across **all** colleges (no college attached) |
| College Admin (college 1) | `admin` | `admin123` | Full access inside Green Valley College        |
| Teacher      | `teacher1`    | `teacher123`    | The [teacher portal](#teacher-portal): own dashboard/timetable, assigned classes, attendance, marks, own leave and salary |
| Accountant (college 1) | `accountant1` | `accountant123` | The [accountant portal](#accountant-portal): fee collection, other income, expenses, payroll, cash/bank, ledger, defaulters, approvals (submit), financial reports — never academics, users, roles or platform admin |
| Principal (college 1) | `principal1` | `principal123` | The [principal portal](#principal-portal): the college-wide board (performance, staff, attendance, results, money, signature queues), read-only academics and finance, plus the decisions that belong to the chair — admissions, transfers, promotions, staff leave and financial approvals |
| Registrar (college 1) | `registrar1` | `registrar123` | The [registrar portal](#registrar-portal): inquiries, admissions, student records, parents, allocation, documents, ID cards, transfers, leaving certificates, admission reports — never fees, salaries, settings or other colleges |
| Examiner (college 1) | `examiner1` | `examiner123` | The [examination controller portal](#examination-controller-portal): exams, date sheets, marks monitoring, award-sheet verification, result compilation/approval, grading policies, report cards — never fees, salaries, users, settings, promotions or admissions |
| Receptionist (college 1) | `reception1` | `reception123` | The [receptionist portal](#receptionist-portal): visitor log, phone log, appointments, parent inquiries, the admission-inquiry front door, student/parent lookup and read-only notices — never fees, salaries, users, settings, promotions, admission approvals or exams |
| Transport Manager (college 1) | `transport1` | `transport123` | The [transport manager portal](#transport-manager-portal): routes, stops, vehicles, drivers, student allocations, vehicle maintenance, the daily bus attendance sheet and the transport-fee schedule — never fees collection, salaries, users, settings, promotions, approvals or exams |
| Librarian (college 1) | `librarian1` | `librarian123` | The [librarian portal](#librarian-portal): book catalog and categories, copy inventory, issuing & returns, the overdue list, fines and student/staff borrowing history — never fees collection, salaries, users, settings, promotions, approvals or exams |
| Student      | `student1`    | `student123`    | Own profile, homework, attendance, results, timetable, fees |
| Parent       | `parent1`     | `parent123`     | View child's attendance, results, homework, fees  |

Every other college gets its own college-admin login created by the platform
super admin — see *Colleges & Platform Admin* below.

**Accountant / Principal / Registrar / Examiner / Receptionist / Transport
Manager / Librarian** logins are ordinary users carrying those roles. The rows
above ship for college 1; for any other college create one with `POST /api/v1/users/`
(`role_id` **5** = Accountant, **6** = Principal, **7** = Registrar, **8** =
Examiner, **9** = Receptionist, **10** = Transport Manager, **11** = Librarian,
requires `create_user`) — the roles and their permission sets
are re-created idempotently on every backend start, so a fresh college always
gets them.

Parents may also sign in with a **family ID** created by their college admin —
see *IDs & Passwords* below; one family login opens every child's records.

---

## Modules & Features

### Colleges & Platform Admin
- The **Colleges** sidebar entry, the page, and every `/colleges` API endpoint are
  reserved for the **platform superadmin** (`platform` / `platform123`, the
  seeded account with no college). College admins — including a superuser flag
  on a college-scoped account — never see the menu item and get a 403 from the API
- **Add College** (super admin only) creates the college **and its college-admin
  login on the same form** — the admin ID and password are entered right there
- Per college card the super admin can **reset the admin ID**, **reset the
  admin password**, and **deactivate / activate** the login (a deactivated
  account cannot sign in and its existing sessions stop working)
- Each card also carries the tenant **Suspend / Activate** kill switch (see
  [Platform Super Admin Portal](#platform-super-admin-portal)): suspending
  stops that college's logins and invalidates its already-issued tokens
  (`Your college is suspended — contact the platform`), activating restores
  them — college-scoped accounts never reach these controls
- Colleges created without a login get a *Create college admin ID* action
- The college admin changes his own password any time under **Settings → Change
  Password** (current password required)
- College and college-admin management is refused to every non-superadmin account,
  including the college admins themselves

### IDs & Passwords (college-managed logins)
- Sidebar entry **IDs & Passwords** (college admins only — permission `view_user`)
  with three tabs: **Students**, **Families**, **Teachers & Employees**
- The college admin creates the ID + password of **his own college's** students,
  families, teachers and employees, and can **reset the ID**, **reset the
  password**, and **deactivate / activate** any of them
- **IDs are derived from the person's code** (shown as a suggestion, editable):
  - admission number `STD-2026-001` → `std2026001`
  - family code `FAM-1-1001` → `fam11001`
  - employee code `TCH001` → `tch001`  
  IDs are unique across the whole system (login is global)
- The password is shown **exactly once** at creation (copy button) — it can be
  reset afterwards but never read back
- **Family login:** parents sign in with the *family* ID + password instead of
  per-child accounts, and `Students → My Children`, homework, attendance, leave
  and fee pages then show **all** of that family's children. Every child later
  linked to the family automatically becomes visible to that login
- Students/parents manage their own password under **Settings → Change
  Password** (current password required); nobody but the admin can open this
  module (`/college-accounts` requires `view_user` / `create_user` / `update_user`
  and is always scoped to the caller's own college)
- **Admissions create these logins automatically** — see
  [Registrar Portal](#registrar-portal): approving an application mints the
  student login and the family login in one step, hands the passwords over
  **once**, and both accounts then appear in this pane (and in **Staff
  Accounts**) like any hand-made one.

### Centralized User & Role Management (Staff Management)
One shared authentication system with Role-Based Access Control — the College
Admin manages **every** staff login of his college from a single screen, and
every portal (Teacher, Accountant, Registrar, …) reads from the same module.

- **Staff Management → Staff Accounts** (`/staff`, permission `view_user`):
  the user table with **Create New Account** — Full Name, Employee ID, Email,
  Mobile, **Primary Role**, extra **roles** (multi-role chips), Department,
  Designation, Username, Status
- **Create = staff record + login in one step**: filling the Employee ID also
  creates the employee row (`teachers`, with `designation`) linked to the new
  user, so the account and the staff record are born together
- **Every new account belongs to a tenant**: the form never asks for a college,
  so the account is stamped with the **creator's** college (the platform
  superadmin — who has no college — still mints platform-level accounts, an
  explicit `college_id` is honoured, and a college admin naming another tenant
  is refused with 403)
- **Deleting a login keeps the staff record**: the employee row survives with
  `user_id = NULL`, and the next account created with that Employee ID
  **re-links to the same person** — salary/attendance history stays intact, no
  duplicate employee, and the ID is never blocked forever
- **Temporary password, shown exactly once** (per-field copy buttons) with
  `must_change_password = true`: the account can only open
  `/change-password` until it picks its own password — every other API
  answers **403 "You must change your password before continuing"**
- **Multi-role**: one login may hold several roles (`user_roles` table) —
  e.g. Teacher **+** Exam Officer. `users.role_id` keeps the **primary** role
  (which portal to land on), and permissions are the **union** of all
  assigned roles, applied identically in the backend guards and the sidebar
- **Role Management** (`/roles`, `view_role`): lists the **built-in** roles
  plus the college's own **custom** roles (`roles.college_id`). Built-ins are
  read-only *as objects* — their grants are customised **per college** through
  `PUT /roles/{id}/permissions`, which writes `role_permission_overrides`
  (row-exists = this college's set replaces the global grant; saving the
  global set deletes the row). Other tenants never see the change
- **Permission matrix**: every permission grouped by module with
  select-all/unselect-all per group; a custom role's grants go straight into
  `role_permissions`
- **Account Activation**: deactivate/activate from the same table — the
  deactivation is **immediate** (`is_active` is re-checked on every request,
  so issued tokens die on the next call)
- **Password Reset** (`POST /users/{id}/password`): issues a new one-time
  password, returns it once, and forces another change on next login
- **Audit Logs** (`/audit`, `view_auditlog`): account creation, role changes,
  permission changes, password resets and deactivations — who did what, to
  whom, when (`audit_logs`)
- **Login History** (`/login-history`, `view_loginhistory`): every sign-in
  attempt for the college, success and failure, with IP and user agent
  (`login_history`)
- **Security rules enforced on the backend**: every user belongs to a tenant;
  a college admin can only manage **his own** college's accounts and roles;
  a college admin **cannot** grant platform superadmin (`is_superuser` only
  settable by an existing superuser); passwords are hashed (bcrypt/passlib);
  JWT auth; permissions checked server-side on every route, not just hidden
  in the menu
- New permission codenames: `view_auditlog`, `view_loginhistory`
  (Admin-only grants; total **277** permissions)
- **Role selection after login**: an account with several roles gets
  `/select-role` to pick which portal to open first (the choice is remembered
  for the session; permissions merge either way)

### Student Management
- Add, edit, delete, and view student profiles
- Student photo upload and document management
- Class and section assignment
- Year-wise academic history per student (see *Student Promotion & Year Closing*)

### Teacher Management
- Teacher profiles with qualifications and documents
- Department membership per teacher (`department_id`, optional — see
  *Departments*)
- Subject assignments per class/section
- Salary and leave management (Employee module) — a teacher reads **only
  their own** payslips and leave history (see
  [Teacher Portal](#teacher-portal))

### Departments (Academic)
- Every college organizes its academics into **departments** — e.g.
  *Information Technology (IT)*, *Mathematics (MATH)*, *English (ENG)*,
  *Science (SCI)* and *Humanities (HUM)* ship with the demo college
- Sidebar entry **Departments** (`/departments`), permission-gated on
  `view_department` (create/update/delete: `create_department`,
  `update_department`, `delete_department` — granted to the College Admin,
  Principal and Teacher leadership roles)
- Full CRUD over `GET/POST /api/v1/departments/` and
  `GET/PATCH/DELETE /api/v1/departments/{id}`: name, code, description and an
  optional **head teacher** (the API rejects a head teacher belonging to
  another college); name and code are unique **per college**
- Each card shows the **head of department**, the **class count** and the
  **teacher count** the department owns; search filters by name or code
- Hierarchy is **College → Department → Class → Section → Student**: a class
  belongs to at most one department (`classes.department_id`) and a teacher
  belongs to one too (`teachers.department_id`), both `ON DELETE SET NULL` —
  deleting a department never deletes classes or teachers, it only unlinks them
- Students have **no** department column of their own; they inherit it through
  their class
- The **Classes** page and the **Teachers** page both carry a department
  filter (`GET /classes/?department_id=`, `GET /teachers/?department_id=`), a
  Department selector in the add/edit form, and show the department on each
  card / row
- Tenant-isolated like everything else: a college only ever lists, reads or
  edits its own departments, and a foreign `id` answers **404**

### Class & Subject Management
- Classes with sections (A, B, C) — each class may sit under a department
  (see *Departments*)
- Subjects with weekly period allocation and lab requirements
- Academic year management

### Attendance
- Daily student attendance (present, absent, late, leave, excused)
- Monthly attendance reports and summaries
- Teacher attendance tracking
- Leave application workflow: a **student applies for their own leave** (and
  cancels it while pending) from **Apply Leave** in the sidebar, a parent
  applies for a child, and staff approve/reject — approving marks attendance
  as leave
- Attendance penalties and fine policies
- Teachers mark attendance for **their assigned sections only** (mark-all-present,
  per-student status, remarks, duplicate-per-date guard, `created_by`/`marked_by`
  audit, corrections after submit) — see [Teacher Portal](#teacher-portal)

### Exams & Results
- Create exams (mid-term, final, monthly)
- Award sheet generation with teacher marks entry
- Excel import/export for marks
- Result calculation with grades, positions, and pass/fail
- Publish and finalize results
- Student/parent result portal

### Student Promotion & Year Closing

The year-end workflow at **Promotions** (`view_promotion` to read, `manage_promotion`
to apply — the **Registrar** holds the extra `submit_promotion` permission, so it
prepares the batch and sends it for approval instead of applying it itself, see
[Registrar Portal](#registrar-portal)).
It runs in four steps and never rewrites history: every student's previous class,
section, roll number, exam results and attendance rows stay exactly as they were.

1. **Choose the years** - pick the closing year and the destination year. If the
   destination year does not exist yet, create it in place: classes, sections and
   their subject links are copied over (fee groups, fee structures and balances are
   **never** copied - they belong to the fee module's own setup).
2. **Class mapping** - map each class to the class it feeds into next year
   (`Class 9` → `Class 10`). The mapping is suggested automatically from the class
   codes, and can be edited. Leave a class empty when it is the final one (Matric /
   O-Level): its students are then suggested for **graduation**.
3. **Review decisions** - a preview lists every student with the final-result
   average, the subjects they failed below their pass marks, and a suggestion:
   - final result **pass** and every subject met its pass marks → *Promote*
   - any subject below its pass marks → *Repeat* (same class level next year)
   - no final result, or marks missing for some subjects → *Review* (decide manually)
   - no next class in the mapping → *Graduate*

   Every suggestion can be overridden per student, with a destination class and
   section (capacity is shown and enforced) plus optional remarks. Graduated and
   withdrawn students are marked inactive in the new year.
4. **Confirm** - the whole batch is processed in a single database transaction:
   either every student succeeds or nothing changes. Roll numbers are kept when
   still free, otherwise the next free one is assigned. Optionally make the new
   year current in the same step.

The **History** tab lists every processed promotion, and each student's profile
shows their year-wise enrollment and promotion decisions. Promotions are guarded
by a unique constraint, so the same student cannot be promoted twice into the same
year, and all endpoints are scoped to the college of the logged-in user.

Permissions: `view_promotion` (view mapping, preview, history) and
`manage_promotion` (save mapping, create the next year, confirm a batch). Both are
granted to the **Admin** role by default; teachers get a 403.

### Fee Management
- Fee heads (tuition, exam fund, sports, etc.)
- Fee groups and structures per class
- Monthly and initial invoice generation
- Payment tracking and receipts (PDF)
- Fee concessions and sibling discount policies
- Family fee profiles and wallet system
- Exam fee schedules

### Homework
- Teachers create homework with attachments
- Calendar view and statistics
- Parent/family view of children's homework (`GET /homeworks/my-children`, see
  [Family Portal](#family-portal))
- Students see **their own** homework grouped subject by subject via
  `GET /homeworks/my`, and submit work from the same page (see
  [Student Portal](#student-portal))
- Staff-only endpoints (`/homeworks/`, `/stats`, `/assigned`, `/my-children`)
  still answer 403 for a Student login

### Timetable
- Auto-generate timetables
- Conflict detection
- View by class, teacher, room, or student

### Reports
- Attendance reports
- Fee reports
- Student reports
- Exam reports
- Teacher reports

### Notifications

Two different things share this name:

**1. The notification bell (per user)**
- In-app notification bell in the top bar (hidden for students)
- Mark as read / mark all read, unread count badge
- Homework and leave events push a notification to the people concerned

**2. The college-wide notification area (sidebar entry `Notifications`, every
role)** — `/notices/`
- The **college admin types** a notification (title + message) **or uploads a
  file** with it — PDF, Office or image files up to 10MB — straight from the
  composer on the page
- **Students, teachers and families read** the very same list; `GET /notices/`
  answers 200 for all four roles
- The college admin keeps full rights: he can **update** the text, **replace the
  attachment** and **delete** a notification. Everyone else is read-only and
  gets **403** from create/update/delete/upload (`test_notices.py`)
- Notices are college-scoped — a college never sees another college's notices
  (a second college's admin gets 404 on someone else's notice)
- Endpoints: `GET/POST /notices/`, `POST /notices/upload`,
  `PUT/DELETE /notices/{id}`, `POST /notices/{id}/attachment`
- Permissions: `view_notice` (granted to Admin, Teacher, Student and Parent)
  plus `create_notice` / `update_notice` / `delete_notice` (Admin only)
- Files are stored under `uploads/notices/{id}/` and served from `/uploads/...`
- **Class announcements are separate**: a teacher posts to a section they teach
  (`POST /announcements/`, audience students/parents/both) and it fans out to
  that section's notification bell — college notices stay admin-only (see
  [Teacher Portal](#teacher-portal))

### Dashboard
- Overview statistics (students, teachers, attendance, fees, exams)
- Charts and visualizations
- Role split: a **Teacher** gets `GET /dashboard/teacher` (own classes only)
  and is **403** on the college-wide `GET /dashboard/` — see
  [Teacher Portal](#teacher-portal); a Student is redirected to their profile

### Student Portal
A student login sees **nothing else in the app** — only their own records
(the staff side of the same data lives in the [Teacher Portal](#teacher-portal)):

| Sidebar item | Backed by |
|---|---|
| My Profile | `GET /students/me` + change password (replaces Settings) |
| Notifications | `GET /notices/` — the college-wide notice board, **read-only** |
| My Homework | `GET /homeworks/my` (grouped by subject) + `GET /homeworks/calendar` |
| Apply Leave | `POST /leave-applications/` for **themselves** + `GET /leave-applications/my` + cancel |
| My Attendance | `GET /attendance/reports/student/{own id}` |
| My Results | `GET /exams/my-results` |
| My Timetable | `GET /timetable/student/{own id}` |
| My Fees | `GET /fee-invoices/students/{own id}/ledger` — **shown by default** |

Enforcement is server-side, not just hidden navigation:

- `forbid_student` is mounted on the `dashboard` and `notifications` routers
  (and inline on `/homeworks/stats` and `/leave-applications/pending`), so each
  of those answers **403** for a Student login (`test_student_portal.py`).
- Homework does not use `forbid_student`: its endpoints scope themselves.
  A student reaches `/homeworks/my` and `/homeworks/calendar` (own class and
  section only), detail/submit only for homework they can actually see (an
  unknown id is 404), while `/homeworks/`, `/stats`, `/assigned` and
  `/my-children` stay 403 and create/update/delete stay staff-only.
- Leave works the same way: `POST /leave-applications/` resolves the student
  from the login (applying for anyone else is 403), `/my` lists only their own
  applications and cancel is self-only — while the college-wide list
  (`GET /leave-applications/` → 403 *"Use /leave-applications/my"*), the review
  queue (`/pending`) and approve/reject stay staff-only.
- Notifications are readable but frozen: `GET /notices/` is 200, any write
  attempt answers 403 (`test_notices.py`).
- `GET /students/my-children` is for parents/family accounts only — a student
  gets 403 and must use `/students/me`.
- Fee access for role `Student` additionally checks the college's opt-out
  switch; a parent is never gated by it.
- The AI Assistant and the notification bell are hidden for students.
- `/dashboard` redirects a student to `/profile` (`/homework`,
  `/attendance/leave` and `/notices` render their own pages instead).

**Settings → Student Portal → "Show fees to students"** is the college admin's
opt-out switch (default **on**, so every student sees their own fees out of the
box). It lives on `/college-settings/student-portal`, a deliberately
non-`/colleges` route, because `/colleges/*` is reserved for the platform
superadmin.

### Family Portal

A **family login (role `Parent`)** gets the *same eight sidebar entries* as the
[Student Portal](#student-portal) — only the data behind them widens from
"me" to "**all of my children**". Everything is **read-only** wherever the
college staff works (the writing side lives in the
[Teacher Portal](#teacher-portal)).

| Sidebar item | Backed by | Scope |
|---|---|---|
| My Profile | `GET /students/my-children` + change password | Lists **their** children (photo, class, roll, status); a family with no children linked yet gets `[]`, not an error |
| Notifications | `GET /notices/` | Same college-wide notice board, **read-only** — create/update/delete/upload answer 403 |
| My Homework | `GET /homeworks/my-children` | Grouped per child: `{student_id, student_name, items[]}`, each item inside that child's own class + section |
| Apply Leave | `POST /leave-applications/` + `GET /leave-applications/my` + cancel | Applies for **their child** (`applicant_type = "parent"`); `GET /leave-applications/` is open but scoped to their own children |
| My Attendance | `GET /attendance/reports/student/{child id}` | Their child only — any other student is **403** |
| My Results | `GET /exams/my-results` | Published results of **their children** |
| My Timetable | `GET /timetable/student/{child id}` | Their child only — any other student is **403** |
| My Fees | `GET /fee-invoices/students/{child id}/ledger` | Their child only — any other student is **403**; never gated by the student fee opt-out |

Enforcement (`test_family_portal.py`):

- `/students/my-children` and `/homeworks/my-children` are **403** for anyone
  who is not a parent/family login (a student must use `/students/me`,
  `/homeworks/my`); among parents the answer is scoped to their own children.
- Cross-child reads are 403: another family's attendance report, timetable and
  fee ledger all answer **403**, and `my-children` never lists a stranger.
- Staff-side writes stay closed: post/edit/delete a notice, mark attendance,
  create homework, the leave review queue (`/leave-applications/pending`) and
  the whole-college student list all answer **403**.
- A family ID the college admin creates through **IDs & Passwords**
  (`POST /college-accounts/family/{id}`) behaves exactly the same on first
  login: profile/notifications/homework/leave/results answer 200 (empty lists
  when nothing is linked yet), everything else is 403.
- Teachers and admins are unaffected by any of this (`test_leave_api.py`,
  `test_homework_api.py`, `test_notices.py` keep covering their side).

The profile page branches by role: **Student** → own record, **Parent** → the
children table, other roles → their account card. All three share the same
`My Login` and `Change Password` cards.

### Teacher Portal

A **teacher login (role `Teacher`)** gets a 14-item workspace sidebar
(`teacherNavItems` in `sidebar.tsx`) and a dedicated dashboard. It is built
around the daily workflow: check the timetable → see assigned classes → mark
attendance → enter homework and lesson progress → enter marks → monitor
performance → communicate.

| Sidebar item | Backed by |
|---|---|
| Dashboard | `GET /dashboard/teacher` — Today's classes, attendance pending, total students, homework pending, upcoming exams, notices, today's timetable + quick actions |
| My Timetable | `GET /timetable/teacher/{own id}` — free/substitution periods; another teacher's id answers **403** |
| My Classes & Students | `GET /teachers/my-classes` (sections, subjects, strength) + `GET /students/` scoped to those sections |
| Attendance | `GET /attendance/section/{id}/marks`, `POST /attendance/` (mark-all-present + individual statuses + remarks), `PUT /attendance/{id}` for corrections, `GET /attendance/?section_id=` history, `GET /attendance/reports/student/{id}` |
| Lesson Planning | `GET/POST/PATCH/DELETE /lesson-plans/` (chapter, topic, objectives, schedule, completed) + `GET /lesson-plans/progress` — syllabus completion % per subject/class/section, visible to the principal/admin |
| Homework & Assignments | `GET /homeworks/assigned` (own combos) + the existing homework create/review/marks flow |
| Examinations & Marks | `GET /award-sheets/` + `GET /award-sheets/{id}` + `POST /award-sheets/{id}/marks` → `/submit` (controller verifies; post-submit changes need approval + audit) |
| Student Performance | `GET /students/performance` — attendance %, published-exam average, homework completion, penalties, open risk alerts (AI summaries stay teacher-reviewed) |
| Communication | `GET/POST/PATCH/DELETE /announcements/` — class announcements that fan out to the section's students **and** parents; college notices are read-only |
| Notifications | `GET /notifications/` (bell) + `GET /notices/` — read-only college notice board |
| Leave Management | `GET/POST /employee/leaves` (own staff leave only) + the embedded student-leave review queue |
| My Salary & Payslips | `GET /employee/salaries` (forced to own `teacher_id`) |
| My Profile | `GET /teachers/me` + assigned classes + change password |
| Account Settings | Change password only |

Security rules enforced server-side (`test_teacher_portal.py`, 116 checks):

- **Every request validates the tenant and the assignment.** A supplied
  `teacher_id` / `college_id` / `class_id` is never trusted: `/lesson-plans/`
  403s on a section you do not teach and on `teacher_id` spoofing,
  `/announcements/` 403s on a foreign section (both for writing *and* for
  `?section_id=` reads), and `/attendance/` refuses a foreign section.
- **No cross-teacher reads.** Lesson plans, announcements, award sheets,
  attendance and the performance watchlist are scoped to your own
  sections/rows; a colleague's plan, sheet or timetable answers **403**.
- **Students are scoped too**: `GET /students/` and `/students/{id}` only
  cover your sections, `/students/performance` is your watchlist only, and
  the college-wide student list is **403**.
- **Salary confidentiality**: `GET /employee/salaries` ignores a spoofed
  `?teacher_id=` and always returns your own slips; `GET /teachers/` and
  `GET /teachers/{id}` **mask `base_salary` to 0** for anyone but an admin
  (your own record keeps its value). Parents and students get 403 on
  `/employee/salaries` and `/employee/leaves`.
- **Staff leave is self-service**: you can file your own leave and read your
  own history, but not a colleague's (403 on create), and **no** teacher can
  approve/reject — even their own (403, admin only).
- **Dashboard split**: a Teacher is **403** on the college-wide
  `GET /dashboard/` (it carries fee and admin totals) and reads
  `/dashboard/teacher` instead; an admin has no teacher dashboard (403).
- Attendance records **who marked and when** (`created_by` on the ledger,
  `marked_by` on every detail, including corrections), rejects a duplicate
  for the same section/date (400) and allows an individual status change
  afterwards.
- Teachers keep their own lesson plans and announcements; admin reads both
  college-wide for monitoring.

New permissions registered for this portal: `view/create/update/delete_lessonplan`,
`view/create/update/delete_announcement` (Teacher + Admin; `view` also to
Student and Parent), `view_ownsalary` (Teacher only) and
`create_leaveapplication` for Teacher (it only unlocks `/employee/leaves` —
`POST /leave-applications/` still rejects teachers with *"Only students and
parents can apply for leave"*).

### Accountant Portal

A **`Accountant` login** gets the
15-item money workspace (`accountantNavItems` in `sidebar.tsx`)
and a dedicated financial dashboard. It owns the college's
money and nothing else: **no** academic writes, **no** user/role management, **no**
platform administration. (The Principal reads the money pages through their own
[principal portal](#principal-portal) instead — same pages, read-only links.)

| Sidebar item | Backed by |
|---|---|
| Dashboard | `GET /accountant/dashboard` — today's/monthly collection, outstanding, today's/monthly expenses, salary payable, cash in hand, bank balance, period income/expense with breakdowns, permission-filtered quick actions, pending-approval count, recent ledger rows |
| Fee Management | `/fees` — search, invoices, full/partial payments, printable receipt PDF, concessions, late fines; **Setup** and *Generate Monthly* are shown only with `view_feeassignment` / `generate_feeinvoice` (see *read-only fee structure* below) |
| Student Fee Accounts | `/fees/ledger` — per-student invoice + payment history and running balance |
| Income Management | `/income` — **Other Income** (donations, rentals, charges) with categories, filters, receipt attachments |
| Expense Management | `/expenses` — date, category, description, amount, method, paid-to, attachment, entered-by, approved-by + approval status |
| Salary & Payroll | `/payroll` — calculate the monthly sheet, open a run, submit → approve → pay, payslip preview + PDF |
| Cash Book | `GET /financial/cash-book` — opening, receipts, payments, running close, custom period |
| Bank Management | `GET /financial/bank-book` + accounts + `POST /financial/transfers` |
| Financial Transactions | `GET /financial/transactions` (the double-entry ledger, filterable) with an **Audit Log** tab (`GET /financial/audit-logs`, `view_audit_log`) |
| Fee Defaulters | `GET /fee-defaulters/` + `/summary` + `/followups` + `POST /fee-defaulters/{id}/reminders` |
| Financial Approvals | `GET/POST /financial-approvals/*` + the thresholds card `GET/PATCH /financial/settings` |
| Financial Reports | `GET /financial-reports/{report}` in JSON, Excel and PDF for all 10 reports |
| Vouchers & Receipts | `POST /fee-challans/generate`, `GET /fee-challans/{id}/pdf`, `POST /fee-challans/{id}/settle`, `GET /fee-invoices/{id}/receipt-pdf`, `GET /qr/invoices/{id}` |
| Financial Documents | `GET /financial/documents` — every attached expense receipt and income slip, openable in place |
| My Profile | Profile + change password |

Money rules enforced server-side (`test_accountant_portal.py`, **153 checks**):

- **One payment, one record.** A fee collection posts straight to the
  `financial_transactions` ledger (`direction` debit = in, credit = out, with an
  `entry_group` tying transfer legs). Other Income is for non-fee money only —
  recording the same receipt in both places would double-count, so the two
  flows never share a payment.
- **Approvals before money moves.** An expense at or above
  `College.expense_approval_threshold` (default ₹10,000) is stored as *pending*
  with a `FinancialApproval` row and **stays out of the ledger and every
  report** until an approver signs it. `decide()` refuses self-approval and
  non-approvers: the Accountant submits, the Principal approves, and the College
  Admin sets the thresholds (`GET/PATCH /financial/settings`, `update_college`).
  The same rule holds for large concessions and (optionally) payroll runs.
- **Transfers are not income.** A cash-to-bank deposit writes two ledger legs
  under one `entry_group` — cash book shows it out, bank book shows it in — and
  the income/expense totals never move.
- **Fee structure is read-only for the Accountant.** The role holds only
  `view_feetype` / `view_feehead` / `view_feegroup` / `view_feestructure` /
  `view_boardfee` (+ `view_feeassignment`), so `/fees/setup` opens with a
  *Read-only* banner and no Add/Edit/Delete buttons; the create/update/delete
  permissions stay with the College Admin. The Principal gets those view
  permissions only (and not `view_feeassignment`), so `/fees/setup` answers 403
  for them.
- **No deletes for the accountant.** There is no `delete_*` permission in the
  role: reversals (and their reasons) belong to the approver, and the audit log
  keeps the trail.
- **Recovery never blocks a student.** `/fee-defaulters/*` returns a
  `policy_note` stating that outstanding fees never block academic activities;
  the reminder action only sends a message — `status` stays `active`.
- **Reports are period-driven**: `today | yesterday | this_week | last_week |
  this_month | last_month | this_year | custom` (+ `year` for the annual
  report) over all ten reports — daily collection, monthly fee, outstanding,
  class-wise collection, expense category, salary, cash book, bank book,
  income & expenditure, annual — each printable (Print/PDF) or downloaded as
  Excel/PDF with an empty-row path handled.
- **Ledger is self-healing**: `_backfill_ledger()` runs at startup and
  gap-fills rows that predate the ledger (skipping wallet, pending and
  reversed sources) without ever blocking boot.
- **Every college-owned financial record carries `college_id`** and is filtered
  by it; a second college's rows are never returned.

The **Principal** no longer borrows the accountant's 15 pages: they run their
own [principal portal](#principal-portal), and `/fees`, `/financial-reports`
and `/approvals` sit in it as read-only links (the write controls are hidden by
`can(...)`, the approvals queue is where they sign off). Granting the role extra
permissions (in `role_permissions`) surfaces the corresponding buttons
automatically, with no code change.

### Principal Portal

A **`Principal` login** (`principal1` / `principal123`) gets the 19-item
leadership workspace (`principalNavItems` in `sidebar.tsx`) and a dedicated
college-wide board (`components/dashboard/principal-dashboard.tsx`). It is the
one seat that reads **every** part of the college — performance, people,
results, attendance, money — while each *decision* stays on the page that owns
it.

| Sidebar item | Backed by |
|---|---|
| Dashboard | `GET /principal/dashboard` — the board described below |
| Students | `GET /students/` — college-wide |
| Teachers | `GET /teachers/` — `base_salary` masked to `0` for a non-admin, as everywhere |
| Staff & Payroll | `GET /employee/list` + `/employee/leaves` + `/employee/salaries` + `/employee/policy`, and the staff-leave review |
| Attendance Overview | `GET /registrar/attendance-overview` — per-section month, read-only |
| Lesson Plans | `GET /lesson-plans/` + `/lesson-plans/progress` — **every** teacher's plans |
| Homework | `GET /homeworks/` + `/homeworks/assigned` — college-wide |
| Examinations | `GET /exams/` — read-only |
| Final Results | `GET /final-results/exams?class_id=` |
| Report Cards | `GET /examiner/report-card` |
| Promotions | `GET /registrar/promotion-requests` + the confirm step (`manage_promotion`) |
| Transfers | `GET /registrar/transfers` + decide (approve / reject) |
| Admissions | `GET /admissions/` + approve / reject / enroll |
| Fee Overview | `GET /fee-invoices/` — read-only, never collects |
| Financial Approvals | `GET /financial-approvals/` + approve / reject — what the accountant submitted |
| Financial Reports | `GET /financial-reports/{report}` — the ten period reports |
| AI Risk Alerts | `GET /risk-alerts/` — every alert in the college |
| Notifications | `GET /notices/` — read-only |
| My Profile | own account card + change password |

**The board — `GET /principal/dashboard`** (period `today | yesterday |
this_week | this_month | this_year | custom`; an unknown value falls back to
`this_month`):

- **KPI row** — active students, teaching staff, attendance % today, exams
  published/total, results awaiting approval, period income, period expenses and
  outstanding fees, each linking to the page behind it.
- **Attendance today** — present / absent / late / leave / excused off the
  day's sheets, with a `not taken` badge when nothing has been marked.
- **Financial summary** — income, expenses, net, outstanding fees and payroll
  awaiting approval for the chosen period, plus a door into the reports.
- **Waiting for your signature** — seven counted queues: financial approvals,
  payroll runs, staff leave, student leave, admissions in progress, transfers +
  withdrawals, promotions.
- **Academic oversight** — lesson plans completed/total, active homework,
  sections marked today and open AI risk alerts.
- **Quick actions** — attendance overview, staff & payroll, staff-leave queue,
  exam results, student performance, lesson plans, approvals, financial reports
  and risk alerts, every one filtered by `can(...)`.

Read-only by design: the board reports and never writes. Every number is
tenant-scoped by `current_user.college_id` and comes from the same tables the
teachers, exam desk and money desk write to, and access is **Principal or
College Admin only** (`_require_leadership`) — a Teacher, Student, Accountant or
Examiner login answers **403** even though each of them holds `view_dashboard`
for their own portal.

`test_principal_portal.py` (77 checks) pins the portal down:

- the role holds **exactly** `PRINCIPAL_PERMISSIONS` (54) ∪
  `EXAMINER_READ_PERMISSIONS` (7) = **60** permissions, and none of the
  forbidden ones: no `create/update/delete_lessonplan`, no notice or
  announcement writes, no `create_attendance`, no `create/update/delete_exam`,
  no `manage_result` / `approve_result` / `update_grade`, no user, role or
  college-settings permission, no platform permission;
- every KPI, academic counter and queue count is compared against the database,
  and every `perm` the board quotes — quick actions **and** queues — is one the
  Principal actually holds, so the board never offers a door that returns 403;
- the oversight reads answer 200 **and stay inside the college** (the plans of
  every teacher, the attendance of the college's own sections);
- the writes stay refused 403: posting a lesson plan, a notice, an attendance
  sheet or an exam, listing users or roles, approving a result — while a
  teacher's own writes are untouched.

### Registrar Portal

A **`Registrar` login** (`registrar1` / `registrar123`) gets the 16-item
admission-lifecycle workspace (`registrarNavItems` in `sidebar.tsx`) and its own
8-KPI dashboard. It runs the whole way from *someone called about admission* to
*a student left with a certificate* — and it owns student **identity and
paperwork**, never money: fee collection, fee structure, salaries, users and
college settings are all outside the role's 38 permissions.

Admission itself is a **shared process**: the Registrar, the College Admin and
the Receptionist run the same `/admissions` workflow with the same
permission gates, so the front desk never depends on one login.

| Sidebar item | Backed by |
|---|---|
| Dashboard | `GET /registrar/dashboard` — 8 KPI cards (total students, new admissions this month, pending inquiries, applications awaiting review, documents pending, awaiting class allocation, recently admitted, withdrawn), pending/recent lists, read-only approval-config badge, permission-filtered quick actions |
| Admission Inquiries | `/admission-inquiries` — `GET/POST/PUT /admission-inquiries/` (student, guardian, contact, interested class, previous college, date, source, remarks; statuses New → Contacted → Visit scheduled → Application submitted → Admission approved / Rejected / Converted) + `POST /{id}/convert` which opens a **draft application from the inquiry** instead of re-typing it |
| New Student Admission | `/admissions` (+ `/admissions/new`, `/admissions/[id]`) — 5-step wizard (personal → parent/guardian → academic → documents → review) over `GET/POST/PUT /admissions/`, `POST /{id}/submit|review|approve|reject|enroll`, `GET/POST /{id}/documents`, and `GET /admissions/sections/seats?class_id=` so only **sections with a free seat** are offered |
| Student Records | `/students` + `/students/[id]` — search by admission number / name, profile, edit, documents, admission history, status, print, ID cards, and the **change history** (`GET /registrar/changes?student_id=` — who, when, from → to) |
| Parent & Guardian Management | `/parents` — `GET/POST /registrar/parents` (search by name/phone/CNIC), `POST /{id}/link` (link extra children — siblings share the family), `POST/DELETE /{id}/portal` (activate/deactivate the shared family login) |
| Class & Section Allocation | `/allocations` — `GET /registrar/allocations` (capacity/occupied/free per section + students awaiting a section) and `POST /registrar/allocations/assign` |
| Student Promotion | `/promotions` — `GET /promotions/mapping|preview|history` (read + local editing of the batch) and `POST /registrar/promotion-requests` → `POST /registrar/promotion-requests/{id}/decide`; pending batches appear in a "awaiting approval" panel |
| Student Transfers | `/transfers` — `GET/POST /registrar/transfers` (section / class / college moves with destination, effective date and reason) + `POST /{id}/decide` for the approver |
| Leaving Certificates | `/leaving-certificates` — `GET/POST/PUT /registrar/withdrawals` (leaving date, reason, last class, destination college, **dues clearance**, property return), `POST /{id}/decide`, `POST /{id}/certificate` (LC or TC, minted `CODE-YEAR-LC0001`), `GET /registrar/certificates` + `GET /registrar/certificates/{id}?format=pdf` |
| Student Documents | `/student-documents` — `GET /registrar/documents?status=pending` queue + `PUT /registrar/documents/{id}` (`verified` / `rejected` with a note; every decision lands in the student's change history) |
| Student ID Cards | `/id-cards` — `GET /registrar/id-cards?class_id=&section_id=&q=` — printable cards carrying **both identifiers** (admission number + internal student code), blood group, class/section and session validity |
| Attendance Overview | `/attendance-overview` — `GET /registrar/attendance-overview?month=YYYY-MM` — per-section summary, **read-only** (marking stays with teachers) |
| Admission Fee Status | `/admission-fees` — `GET /registrar/admission-fees` — invoiced/paid/outstanding and clearance per student, **read-only** (no write endpoint exists on this desk) |
| Admission Reports | `/registrar-reports` — `GET /registrar/reports/{report}` for all **10 reports** (new admissions, class list, section strength, gender, age, pending applications, incomplete documents, withdrawn, promotions, parent contacts) with class/section/date/status/q filters, in **JSON, Excel and PDF** |
| Notifications | `/notices` — college announcements, same as every other role |
| My Profile | Profile + change password |

Rules enforced server-side (`test_registrar_portal.py`, **359 checks**):

- **Admission numbers are minted once, per college.** Approval assigns
  `COLLEGE-CODE-YEAR-00001` from an atomic `admission_number_sequences` row with a
  **unique constraint on `(admission_number, college_id)`**, so two colleges may
  both hold `...-2026-00001` but one college never repeats itself. Students carry
  **two identifiers**: the human-readable admission number and the internal
  `student_id`.
- **Configurable approval.** With `colleges.admission_requires_approval = false`
  (the default) the Registrar approves their own applications; when the college
  switches it on, `POST /admissions/{id}/approve|reject` refuses anyone without
  `manage_admission` — *"This college requires Principal/Admin approval for
  admissions"*. The switch is read at `GET /college-settings/admissions`; only
  `PATCH` with `update_college` can change it, so the Registrar sees the rule but
  cannot rewrite it.
- **Workflow is explicit**: draft → submitted → under review → approved →
  enrolled (or rejected). The student row **only exists after approval** — the
  admission number, the family record and the current-session enrollment are all
  materialised at that moment, and the application's documents are re-pointed to
  the new student.
- **Confirmation mints the logins** (`test_admission_portal_accounts.py`, 6
  tests). The approving call creates **two** accounts in the same transaction:
  the **student** login derived from the internal student code
  (`2026-1A-1003` → `20261a1003`, role *Student*) and **one family** login
  derived from the family code (`FAM-1-1001` → `fam11001`, role *Parent*) that
  opens every child of the household. Both passwords are generated server-side,
  hashed on the spot and returned **exactly once** — in the `credentials` array
  of the `POST /admissions/{id}/approve` response — behind a *"shown once"*
  dialog with copy buttons; they can never be read back afterwards, only reset
  from **Staff Accounts** / **IDs & Passwords**. Both accounts are flagged
  `must_change_password`, so the generated password only opens the
  change-password screen (everything else answers
  `403 You must change your password before continuing`).
  The accounts are ordinary tenant users, so they show up **automatically in
  the Staff Accounts pane** the moment they are created.
- **Never re-keyed.** `POST /{id}/enroll` runs the same routine as a safety net
  for older/imported applications and returns `credentials: []` when the logins
  already exist — an existing student or family keeps its ID and password.
  A **sibling** admitted into the same household reuses the same family login
  (guardians are matched by phone + role, so the family is found), and the
  original family password then shows **both** children. Re-approving an
  already-approved application is refused by the state machine (`409`), which
  is what makes the passwords single-use.
- **Guardians are reused, never duplicated.** Step 2 searches existing parents
  by phone/name; a shared landline is matched *role-compatibly* so a father and
  mother are never merged into one person. Siblings land in the same `family`
  and share one portal login — the existing family module is reused as-is.
- **Capacity is a hard bound.** Sections are offered with their free-seat count,
  a full section is refused (`409`), and approving an admission re-checks the
  seat so two applications cannot claim the last one.
- **Enrollment history is append-only.** `students` (identity) is separate from
  `student_enrollments` (class/section/session): a move writes a new enrollment
  row and a `StudentTransfer` log entry with `decision_note = "Class/section
  allocation"` — the previous placement is never overwritten.
- **Promotions are submit-only for the Registrar.** The role holds
  `submit_promotion` but not `manage_promotion`, so the batch is sent as a
  `PromotionRequest` and applied **only** when an approver (Principal / College
  Admin) calls decide — approval runs the same confirm transaction, rejection
  changes nothing. Nothing is ever auto-promoted.
- **Withdrawals are submit-only too.** Approval (`approve_studentwithdrawal`)
  refuses while `dues_status = pending` (*"Outstanding dues must be cleared
  (or waived) before approval"*), and on approval the student is set to
  `withdrawn` and their enrollment archived — **academic and financial history
  is kept forever, never deleted**. Certificates (`create_studentcertificate`)
  can only be issued from an `approved` withdrawal, once.
- **Money stays with the Accountant.** Attendance and fee status are readable
  (a registrar needs them to quote a record on a transfer or LC) but there is
  **no endpoint on this desk that writes a financial row**; fee structure,
  collection, payroll and settings permissions are simply not in the role.
- **Reports are tenant-scoped and exportable**: the same 10 reports return JSON
  on screen and the identical rows as `.xlsx` / `.pdf` (fetched through the
  authenticated client, so no file is reachable without a token).
- **Every college-owned record carries `college_id`** and is filtered by it — a
  registrar never sees another college's inquiries, students, parents,
  certificates or transfers.

The **Principal / College Admin** pages pick the same screens up through
`can(...)`: approve/reject buttons appear where the Registrar only sees
"awaiting Principal approval", and granting the role extra permissions (in
`role_permissions`) surfaces the corresponding controls with no code change.

---

### Examination Controller Portal

A **`Examiner` login** (`examiner1` / `examiner123`) gets the 13-item
examination workspace (`examinerNavItems` in `sidebar.tsx`) and its own KPI
dashboard. It owns the **exam calendar and the results chain** end to end —
date sheets, watching marks come in, verifying award sheets, compiling and
approving results, the grading scale and report cards — and nothing else: fees,
salaries, users, roles, college settings, promotions, admissions and other
colleges are all outside the role's **28 permissions**.

| Sidebar item | Backed by |
|---|---|
| Dashboard | `GET /examiner/dashboard` — 12 KPI cards (exams, published, awaiting approval, published/draft date sheets, exams with no date sheet, verified vs total award sheets, corrections pending, grading bands), upcoming exams, the awaiting-sign-off queue, recent/pending sheets and permission-filtered quick actions |
| Examinations | `/exams` (+ `/exams/[id]`) — create/edit exams and their paper list; **delete is Admin-only** (`delete_exam` is not in the role), and the direct marks-entry table on `/exams/[id]` is read-only without `create_examresult` (marks arrive through award sheets) |
| Date Sheet | `/date-sheet` — `GET/POST /exam-schedules/`, `PATCH/DELETE /exam-schedules/{id}`, `POST /exam-schedules/publish` — one row per paper (date, start/end time, venue, notes) saved in a **single bulk upsert**; publishing refuses an empty sheet or two papers booked at the same moment (*"Two papers start at the same time …"*), and editing a published row drops it back to draft so students stop seeing it |
| Marks Monitoring | `/marks-monitor` — `GET /examiner/marks-monitor` (aggregate: every exam's draft/submitted/verified/correction counts + pipeline stage) and `?exam_id=` for the per-sheet drill-down (teacher, roster, marks progress, complete flag) |
| Award Sheets | `/award-sheets` — the oversight queue over `GET /award-sheets/` with exam/status filters, per-sheet `verify`, per-exam `bulk-verify` and correction accept/reject, linking into the full workbench at `/exams/[id]/award` |
| Result Compilation | `/result-compilation` — `POST /exams/{id}/calculate` over the **verified** sheets → totals, %, grade and position per student, then `GET /exams/{id}/results` to read them back. Compiling never publishes |
| Result Approval | `/result-approval` — `POST /examiner/exams/{id}/approve` stamps `exams.approved_by` / `approved_at`, then the shared `POST /exams/{id}/finalize` publishes. Approving refuses when nothing is calculated (*"Calculate the results before approving them"*) or when results are already published |
| Grading Policies | `/grading-policies` — `GET/POST/PATCH/DELETE /grades/` — the per-college percentage bands every report card is graded against (bands are college-scoped) |
| Final Results | `/final-results` — the shared class-level compilation (`POST /final-results/calculate`) the Admin uses |
| Report Cards | `/report-cards` — `GET /examiner/report-card?exam_id=&student_id=&format=json\|pdf\|excel` — college/exam/student header, per-subject marks, totals, grade, position, pass status and who approved it; Excel/PDF come back through the authenticated client as a blob |
| Exam Reports | `/reports` — the existing report suite, permission `view_report` |
| Notices / My Profile | College announcements + profile / change password |

Rules enforced server-side (`test_examiner_portal.py`, **179 checks**):

- **The role is exactly 28 permissions** (`EXAMINER_PERMISSIONS` in
  `app/main.py`): exam CRUD without delete/publish, date-sheet view/create/
  update, award-sheet view/create/review, `manage_result` + `approve_result`,
  final-result view/manage, grade view/create/update/delete, `view_reportcard`,
  `view_report`, and the context permissions (student, class, section, subject,
  academic year, QR, dashboard, notice, notification). The forbidden set
  (`delete_exam`, `publish_exam`, `create_student`, `create_parent`,
  `view_feeinvoice`, `create_feepayment`, `view_employeesalary`, `create_user`,
  `view_role`, `update_college`, `manage_promotion`, admission approvals …) is
  asserted to be absent, and each of those endpoints is called as the Examiner
  to prove it answers **403**.
- **Award-sheet oversight is shared with the Admin.** `_oversees_all_sheets`
  (superuser or role `Admin` / `Examiner`) is what lets this desk verify,
  decide corrections and read every section's sheet; a plain **teacher is still
  refused** with *"Only the college admin or the examination controller can
  perform this action"*, and still only lists the sheets assigned to them.
- **The chain runs end to end from this login**: generate → enter marks →
  submit → verify (bulk) → `calculate` → `approve` → `finalize` → read the
  published result as the student, then print the report card as JSON, Excel
  and PDF.
- **Dashboard KPIs are compared against the database** (exams, published,
  award sheets by status, grading bands, date-sheet counts) rather than
  trusted, and the awaiting-approval count re-queried after publication.
- **Date sheets are college-owned and clash-checked**: rows carry `college_id`,
  a subject may appear **once per exam** (`uq_exam_schedule_subject`), foreign
  subjects are refused, students only read **published** rows **of their own
  class** (`GET /exam-schedules/student`), and a college-3 exam id is a 404 from
  every examiner endpoint (schedule save, monitor, approval, report card) and
  never appears in the pipeline.
- **The Principal gets the read-only half** (`EXAMINER_READ_PERMISSIONS`:
  view exams, award sheets, date sheets, grades, final results, report cards,
  reports — 7 permissions in total now) while `approve_result` and
  `update_grade` are asserted to be absent.
- **Everything created is removed**: exams, subjects, results, award sheets
  (and their marks), schedules, extra grade bands and the college-3 probe rows
  are deleted against id floors, the seven original grade bands are restored
  row by row, and the baseline (students 25, permissions 290, `exam_schedules`
  0, Examiner 28) is re-checked at the end.

---

### Receptionist Portal

A **`Receptionist` login** (`reception1` / `reception123`) gets the 10-item
front-desk workspace (`receptionistNavItems` in `sidebar.tsx`) and its own
9-KPI dashboard. It runs everything that happens *at the door*: who walked in,
what was said on the phone, what was promised for the days ahead, what current
parents ask about, and the first contact of every admission lead — and nothing
else. Money, users, roles, college settings, promotions, exams and admission
approvals are all outside the role's **28 permissions**.

Four tables were added for this desk (`app/models/reception.py`): `visitor_logs`,
`phone_calls`, `appointments` and `parent_inquiries` — all college-owned like
everything else here.

| Sidebar item | Backed by |
|---|---|
| Dashboard | `GET /reception/dashboard` — 9 KPI cards (visitors today / on site, calls today split incoming vs outgoing, appointments today / pending, open parent inquiries, open admission inquiries), recent visitors and calls, upcoming appointments, both open-inquiry queues and the six quick actions |
| Front Desk (Visitors) | `/front-desk` — `GET/POST /reception/visitors`, `PATCH /reception/visitors/{id}` — check a visitor in with purpose, who they came to see and an optional student link, search/filter (on site / left), stamp the check-out (or re-open it) |
| Phone Calls | `/phone-calls` — `GET/POST /reception/calls`, `PATCH /reception/calls/{id}` — incoming/outgoing, caller, number, topic, duration, notes, optionally pinned to a student or an admission inquiry; direction and text filters |
| Appointments | `/appointments` — `GET/POST /reception/appointments`, `PATCH /reception/appointments/{id}` — book title/person/date/time, then walk each booking through scheduled → completed / cancelled / no-show (and back with *Rebook*) |
| Admission Inquiries | `/admission-inquiries` — the shared front door with the Registrar: record and update leads, `POST /{id}/convert` opens a draft application, then `submit`/`review` it — while `approve`/`reject`/`enroll` stay **403** |
| Parent Inquiries | `/parent-inquiries` — `GET/POST /reception/parent-inquiries`, `PATCH /reception/parent-inquiries/{id}` — a question from a CURRENT family (subject, channel: phone/walk-in/email/whatsapp/other, optional student + parent links) tracked open → follow-up → resolved with the answer given |
| Student Search | `/student-search` — `GET /reception/students` — the desk's compact lookup (debounced): name, admission number, father's name or phone match → class/section, roll and both parents' phone numbers; read-only |
| Notices / Announcements | The shared communication pages, **read-only**: `view_notice` / `view_announcement` only, so `POST /notices/` and `POST /announcements/` answer **403** |
| My Profile | Profile / change password |

Rules enforced server-side (`test_receptionist_portal.py`, **150 checks**):

- **The role is exactly 28 permissions** (`RECEPTIONIST_PERMISSIONS` in
  `app/main.py`): view/create/update for the four front-desk tables (12), the
  shared admission front door (`view/create/update_admissioninquiry`,
  `view/create/update_admission`, `view/create_studentdocument`), the lookups
  (`view_student`, `view_parent`, `view_class`, `view_section`) and context
  (`view_dashboard`, `view_notification`, `view_notice`, `view_announcement`).
  The forbidden set (`approve_admission`, `create_student`, `create_parent`,
  `create_notice`, `view_feeinvoice`, `create_feepayment`, `view_employeesalary`,
  `create_user`, `view_role`, `update_college`, `manage_promotion`,
  `create_exam` …) is asserted absent, and each is called as the Receptionist to
  prove it answers **403** — including `POST /admissions/{id}/approve`.
- **Dashboard KPIs are compared against the database** (today's visitors,
  who is still inside, today's calls by direction, pending appointments, both
  open-inquiry queues) rather than trusted, and re-counted after each write.
- **Validation answers 400 with the allowed values** in the message:
  `direction must be one of incoming, outgoing`,
  `status must be one of scheduled, completed, cancelled, no_show`,
  `status must be one of open, follow_up, resolved`,
  `channel must be one of phone, walk_in, email, whatsapp, other`.
- **Links are checked, not trusted**: a student/parent/admission-inquiry id
  that does not exist **in this college** is a 404 (`Student not found`,
  `Parent not found`, `Admission inquiry not found`), and a required
  `purpose` / `phone` / `subject` / `appointment_date` is a 422.
- **The admission front door is shared but stops short**: record → contacted →
  convert (twice → **409**) → `submit` → `review` all work from this login,
  while approve/reject/enroll answer **403** — the Registrar/Admin keep the
  decision.
- **Tenant isolation**: college-3 probe rows in all four tables (plus a lead and
  a student) are invisible in every list and dashboard, and patching one by id
  is a **404**; the college-3 probe student never appears in the lookup.
- **The Admin inherits the desk** (granted the same set, 277 permissions now)
  while the **Principal does not** get the front-desk writes, and a deactivated
  `reception1` cannot log in (**403**).
- **Everything created is removed** against id floors, the college-3 probe rows
  are cleaned by name, and the baseline (students 25, users 65, permissions
  290, roles 11, Receptionist 28) is re-checked at the end.

---

### Transport Manager Portal

A **`Transport Manager` login** (`transport1` / `transport123`) gets the 8-item
fleet workspace (`transportManagerNavItems` in `sidebar.tsx`) and its own
9-KPI dashboard. It runs everything that keeps the buses moving: routes and
their stops, the vehicles, the drivers who carry them, which student rides
which bus, the upkeep booked against each vehicle, the daily bus sheet, and
the monthly transport-fee schedule that follows from all of that — and nothing
else. Fee collection, salaries, users, roles, college settings, promotions,
approvals and exams are all outside the role's **15 permissions**.

Three tables were added for this desk (`app/models/transport.py`):
`transport_drivers`, `transport_maintenance` and `transport_attendance` —
alongside the shared fleet tables (`transport_routes`, `transport_stops`,
`transport_vehicles`, `student_transport_assignments`) the whole college
already used.

| Sidebar item | Backed by |
|---|---|
| Dashboard | `GET /transport/dashboard` — 9 KPI cards (routes, stops, vehicles, active drivers, active assignments, students riding, open maintenance, maintenance due, marked today), the monthly transport-fee total, the vehicle load, the due-maintenance queue, recent assignments and the six quick actions |
| Fleet (Routes & Vehicles) | `/transport` — the existing three-tab page: routes + their stops (fee per stop), vehicles with seat capacity and driver contact, and student assignments (route/stop/vehicle, route vs custom fee, start/end, end early or delete) |
| Drivers | `/transport/drivers` — `GET/POST /transport/drivers`, `PATCH/DELETE /transport/drivers/{id}` — name, phone, license + expiry, experience, status (active / on leave / inactive) and an optional vehicle link; linking a driver mirrors the contact onto the vehicle row |
| Maintenance | `/transport/maintenance` — `GET/POST /transport/maintenance`, `PATCH /transport/maintenance/{id}` — book service / repair / insurance / fitness … against a vehicle with cost, vendor, status (scheduled → in progress → completed) and a next-due date; records are kept, never deleted |
| Bus Attendance | `/transport/attendance` — `GET /transport/attendance/roster?date=`, `POST /transport/attendance`, `PATCH /transport/attendance/{id}` — the day's riders with their existing mark merged in; present/absent toggles and one bulk save that upserts per student (re-saving corrects, never duplicates) |
| Transport Fees | `/transport/fees` — `GET /transport/fee-assignments` — who rides, what they pay (custom override > stop charge > route standard) and whether the scheduled `Transport Fee` line in each challan agrees; read-only, collection stays with the Accountant |
| Notices | The shared communication page, **read-only**: `view_notice` only, so `POST /notices/` answers **403** |
| My Profile | Profile / change password |

Rules enforced server-side (`test_transport_manager_portal.py`, **216 checks**):

- **The role is exactly 15 permissions** (`TRANSPORT_MANAGER_PERMISSIONS` in
  `app/main.py`): the shared transport module (`view/create/update/delete_transport`),
  maintenance (`view/create/update_maintenance`), the bus sheet
  (`view/create/update_transportattendance`) and context (`view_student`,
  `view_dashboard`, `view_notification`, `view_notice`, `view_announcement`).
  The forbidden set (`view_feeinvoice`, `create_feepayment`, `view_finance`,
  `view_employeesalary`, `create_user`, `view_role`, `update_college`,
  `manage_promotion`, `create_exam`, `create_notice`, `create_grade`,
  `approve_admission`, `create_student` …) is asserted absent, and 19
  endpoints are called as the Transport Manager to prove each answers **403**.
- **Dashboard KPIs are compared against the database** (all nine, SQL-side)
  rather than trusted, plus the monthly fee total, the vehicle load, the
  due-maintenance queue and the recent-assignment list re-checked after the
  day's writes.
- **Seats are enforced with 409**: a vehicle counts its active,
  effective-today assignments against `capacity`, so the third rider on a
  2-seat bus gets `Vehicle TM-BUS-01 is at capacity (2 seats)` — re-saving an
  existing assignment does not trip its own check, and a route with riders
  cannot be deleted (`Cannot delete: students are assigned to this route…`).
- **The fee line follows the assignment**: every create/update re-syncs the
  student's scheduled `Transport Fee` at the effective fee (custom > stop >
  route); raising the route price reprices route-fee riders only, a stop
  charge survives it, deleting the stop falls riders back to the route fee, a
  custom override wins over both, and deleting an assignment deactivates the
  line — issued challans are never rewritten.
- **Validation answers 400 with the allowed values** in the message:
  `status must be one of active, on_leave, inactive`,
  `maintenance_type must be one of service, oil_change, tyres, repair, insurance, fitness, other`,
  `status must be one of scheduled, in_progress, completed`,
  `status must be one of present, absent`.
- **The bus sheet upserts**: one `(student, date)` mark per row — re-saving
  flips the status instead of duplicating, the roster merges existing marks
  back in, the denormalized route/vehicle come from the assignment, and an
  unknown student is a 404.
- **Tenant isolation**: college-3 probe rows in all six fleet tables (plus a
  student) are invisible in every list and dashboard, patching or deleting one
  by id is a **404** with the exact `… not found` message, and another
  college's student / vehicle / route is refused on create.
- **The Admin inherits the fleet** (granted the same set, 277 permissions
  now) while the **Principal gets none of the 10 fleet permissions**, and a
  deactivated `transport1` cannot log in (**403**).
- **Everything created is removed** against id floors (plus a name-based
  sweep for crashed runs), the college-3 probe rows are cleaned by name, and
  the baseline (students 25, users 65, permissions 290, roles 11,
  Transport Manager 15, `fee_invoices` 153, `student_fee_assignments` 120) is
  re-checked at the end.

---

### Librarian Portal

A **`Librarian` login** (`librarian1` / `librarian123`) gets the 8-item
workspace (`librarianNavItems` in `sidebar.tsx`) and its own 8-KPI dashboard.
It runs the whole reading room: the book catalog and the categories it files
under, the live copy inventory, issuing and taking returns at the desk, the
overdue list, the fine book, and every student's and staff member's borrowing
history — and nothing else. Fee collection, salaries, users, roles, college
settings, promotions, approvals and exams are all outside the role's
**20 permissions**.

Four tables were added for this desk (`app/models/library.py`):
`book_categories`, `books` (with `copies_total` / `copies_available` as live
inventory), `book_issues` (a loan is a row — student **XOR** staff, never
deleted) and `book_fines` (pending / paid / waived, never deleted). Loans and
fines have **no delete endpoints at all** (`DELETE` answers **405**), so the
history only ever grows.

| Sidebar item | Backed by |
|---|---|
| Dashboard | `GET /library/dashboard` — 8 KPI cards (books, categories, copies on shelf, copies out, on loan now, overdue, returned, fines pending), the pending-fine total, the overdue queue, recent loans and the six quick actions |
| Book Catalog | `/library` — `GET/POST /library/books`, `PATCH/DELETE /library/books/{id}` (search by title/author/ISBN, filter by category or free copies only, shelf location and copy count) plus `GET/POST /library/categories`, `PATCH/DELETE /library/categories/{id}` with each category's book count |
| Issue & Returns | `/library/issue` — `GET/POST /library/issues`, `PATCH /library/issues/{id}` — issue a book to a student **or** a staff member (only free copies are offered, default due date +14 days), stamp a return, reschedule the due date, and open a borrower's history from any row |
| Overdue Books | `/library/overdue` — `GET /library/overdue` — worst offender first with days late and the fine it will cost; taking the return here stamps today and raises the fine automatically |
| Fines | `/library/fines` — `GET/POST /library/fines`, `PATCH /library/fines/{id}` — filter by pending/paid/waived, record a manual fine (damage, loss), mark it paid or waive it; settled fines are kept, never deleted |
| Notices | The shared communication page, **read-only**: `view_notice` only, so `POST /notices/` answers **403** |
| Announcements | The shared announcements page, **read-only** — `POST /announcements/` answers **403** |
| My Profile | Profile / change password |

Rules enforced server-side (`test_librarian_portal.py`, **209 checks**):

- **The role is exactly 20 permissions** (`LIBRARIAN_PERMISSIONS` in
  `app/main.py`): the catalog (`view/create/update/delete_book`,
  `view/create/update/delete_bookcategory`), lending
  (`view/create/update_bookissue`), fines
  (`view/create/update_bookfine`) and context (`view_student`, `view_teacher`,
  `view_dashboard`, `view_notification`, `view_notice`, `view_announcement`).
  The forbidden set (`view_feeinvoice`, `create_feepayment`, `view_finance`,
  `create_user`, `view_role`, `update_college`, `manage_promotion`,
  `create_exam`, `create_notice`, `create_grade`, `approve_admission`,
  `create_student` …) is asserted absent, and 20 endpoints are called as the
  Librarian to prove each answers **403**.
- **Dashboard KPIs are compared against the database** (all eight, SQL-side)
  rather than trusted — twice, at the baseline and after the day's writes —
  plus the pending-fine total, the overdue queue and the recent-loan list.
- **The copy inventory is an invariant**: issuing takes a copy off the shelf,
  returning puts it back, and the shelf count can never drop below the copies
  already on loan (`Cannot lower the shelf count: 2 copies are on loan`) —
  raising or lowering `copies_total` keeps `available = total - out`. A
  no-copies issue answers **409**
  (`No copies available: all 2 of 'LIB Test Atlas' are on loan`), and a
  category with books cannot be deleted
  (`Cannot delete: books are filed under this category. Move them first.`).
- **One loan per borrower per book**: a second issue of the same book to the
  same borrower is a **409**, sending both a student and a staff member (or
  neither) is a **400**
  (`Choose exactly one borrower: a student or a staff member`), and
  `due_date must be on or after issue_date`.
- **Returns keep the record**: a late return raises the fine automatically
  (6 days × 10 = **60.0**, `Overdue: 6 day(s) late`), on-time returns raise
  nothing, a second return is a **409** (`This loan is already returned`) and
  a returned loan cannot be rescheduled. Loans and fines answer **405** on
  `DELETE` — history is never destroyed.
- **Fines validate their status**: `status must be one of pending, paid,
  waived` on create and on the list filter, both **400**, and an unknown loan
  or fine is a **404**.
- **Delete guards**: a book with borrowing history cannot be deleted
  (`Cannot delete: this book has borrowing history.`), while an untouched
  book and an empty category go cleanly.
- **Borrowing history** reads any student's or staff member's full loan list
  (open and returned), with **404**s for unknown borrowers and a **400** for a
  bad borrower type.
- **Tenant isolation**: college-3 probe rows in all four library tables (plus a
  student) are invisible in every list and dashboard, patching or deleting one
  by id is a **404** with the exact `… not found` message, and another
  college's student / category is refused on create.
- **The Admin inherits the desk** (granted the same set, 277 permissions now)
  while the **Principal gets none of the 14 library permissions** (only the 5
  shared context ones), and a deactivated `librarian1` cannot log in
  (**403**).
- **Everything created is removed** against id floors (plus a name-based
  sweep for crashed runs), the college-3 probe rows are cleaned by name, and
  the baseline (students 25, users 65, permissions 290, roles 11, Librarian
  20, `fee_invoices` 153, `student_fee_assignments` 120, `fee_heads` 6) is
  re-checked at the end.

---

### Platform Super Admin Portal

The **`superadmin` login** (`superadmin` / `SuperAdmin@123`) — the account with
**no college attached** — gets the 8-item `platformNavItems` workspace and its
own platform dashboard: the whole SaaS business (tenants, MRR, overdue money,
open tickets) instead of any one college's academic numbers. This layer sits
*above* RBAC: it adds **no permission codenames and no roles**, so the
baselines stay **permissions 290 / roles 11**, and every `/platform/*` endpoint
is gated structurally by `platform_admin` (`is_superuser AND college_id IS
NULL`). A college-scoped superuser — `admin`, who *is* a superuser — gets **403**
`Only the platform superadmin can manage the platform` on all of them.

Five tables were added for this layer (`app/models/platform.py`):
`subscription_plans` (the seeded price list), `subscriptions` (one row per
college, unique), `platform_invoices` (one per subscription per month, unique),
`platform_payments` and `support_tickets`. Money history is **never deleted** —
invoices and payments have **no `DELETE` route at all** (405/404), an invoice is
settled by a payment or waived, and a subscription with invoices must be
*cancelled* rather than removed.

| Sidebar item | Backed by |
|---|---|
| Dashboard | `GET /platform/dashboard` — KPI cards (tenants, active, MRR, overdue, unpaid, paid this month, open tickets, platform users), the money-owed card, the per-college stats table and the six quick actions |
| Tenants (Colleges) | `/colleges` — the existing college cards + admin controls, now with a **Suspend / Activate** button per college: suspension flips `colleges.is_active`, which refuses login **and** kills that college's already-issued tokens on their next request (`Your college is suspended — contact the platform`) |
| Plans & Subscriptions | `/platform/subscriptions` — `GET/POST/PATCH/DELETE /platform/plans` (duplicate code 400, in-use 409) and `GET/POST/PATCH/DELETE /platform/subscriptions` (one per college **409**, fee defaults to the plan's price, moving plans re-prices, cancel stamps `end_date`, invoiced delete 409 `Cancel it instead`) |
| Billing (Invoices) | `/platform/billing` — `POST /platform/invoices/generate` for any month (idempotent: re-running reports `created 0, skipped N`), `GET /platform/invoices` (filters: status/college/month, `overdue` **computed from the due date** on read), `PATCH /platform/invoices/{id}` (waive/reinstate; `overdue` can never be PATCHed) |
| Payments | `/platform/payments` — `GET/POST /platform/payments` (one accepted payment settles its invoice; overpay 400, waived/already-paid 409, bad method 400); no delete, the ledger only grows |
| Platform Users | `/platform/users` — the **college-less** accounts only (`POST/PATCH/DELETE /platform/users/{id}`, `POST …/password`): duplicate username/email 400, the last platform superadmin cannot be demoted, deactivated or deleted (`Cannot demote: last platform superadmin` / `Cannot deactivate: last platform superadmin` / `Cannot delete yourself`) |
| Support Tickets | `/platform/support` — `GET/POST/PATCH/DELETE /platform/tickets` (status/priority/college filters, invalid values 400; resolving stamps `resolved_at`, reopening clears it; tickets — unlike money — may be deleted) |
| My Profile | Profile / change password |

Rules enforced server-side (`test_superadmin_portal.py`, **165 checks**):

- **The gate is structural**: a college-scoped superuser, a receptionist, a
  student and college 3's admin are each refused with the exact platform string
  on **all 11 probed routes** (the probes use unknown ids and the suite's own
  markers, so even a broken gate would leave no residue).
- **The price list behaves**: 3 seeded plans (`BASIC`/`STANDARD`/`ENTERPRISE`),
  code uppercased on create, duplicate code **400** `Plan code already exists`,
  an in-use plan refuses delete **409**, an unused one deletes and re-seeds.
- **One deal per college**: a second subscription is **409**, the fee defaults
  to the plan's price and to *today* as the start date, moving plans re-prices
  in both directions, `status must be one of trial, active, past_due,
  cancelled` answers **400** on create, patch and list filter.
- **Billing is idempotent and computed**: the bulk generator bills every live
  subscription with `due_date = month end`, re-running (even with a mid-month
  day) creates **0** and skips the rest, back-dated months read as `overdue`
  while current-month invoices stay `pending`, and `PATCH status=overdue`
  answers **400** because overdue is derived from the due date, never stored.
- **Money is never destroyed**: `DELETE` on an invoice is **405**, on a payment
  **404/405**; one payment settles its invoice (a second is **409**), overpaying
  is **400** `cannot exceed the invoice amount`, paying a waived invoice is
  **409**, and an invoiced subscription refuses delete **409** `Cancel it
  instead` while cancelling stamps `end_date`.
- **The platform cannot lock itself out**: demoting or deactivating the last
  platform superadmin answers **400** with the exact guard strings, deleting
  yourself answers **400** `Cannot delete yourself`, while a second superadmin
  may be created, promoted and removed freely.
- **Suspension is a true kill switch**: suspending college 1 blocks its login,
  its refresh **and** its existing tokens — each **403** with `Your college is
  suspended — contact the platform` — a college-scoped superuser's token dies
  too, the platform superadmin stays logged in throughout, and activating
  restores everything (double-suspend/double-activate are **400**).
- **Dashboard KPIs are compared against SQL** field-by-field while the suite's
  data is live (all twelve KPIs plus the per-college rows), then re-checked
  after cleanup: no money, no tickets, both tenants active, every college row
  back to `plan_name: null`.
- **Everything created is removed** against id floors plus a marker-scoped
  sweep (`SUITE` notes/code/subject, `suite.*` usernames) for crashed runs, and
  the baseline (students 25, users 65, permissions 290, roles 11, Admin 288,
  `fee_invoices` 153, `student_fee_assignments` 120, `fee_heads` 6, the 3
  seeded plans) is re-checked at the end.

---

## API Documentation

Once the backend is running, visit:

- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

All endpoints are under `/api/v1` and require a Bearer token (except `/auth/login` and `/auth/refresh`).

---

## Role-Based Access Control

| Role        | Capabilities                                                       |
|-------------|--------------------------------------------------------------------|
| Platform Super Admin | The [platform super admin portal](#platform-super-admin-portal): the tenant list with **suspend / activate** (a suspended college's logins and existing tokens die immediately), the subscription price list, one subscription per college, bulk idempotent monthly invoices with computed overdue, the payment ledger, the platform's own college-less staff accounts and the support desk — **no** new permission codenames, granted structurally by `is_superuser AND college_id IS NULL`, so a college-scoped superuser gets 403 on every `/platform/*` route and the 290-permission baseline never moves |
| Super Admin | Full access to all modules across all colleges (the college-scoped college admin sees every module of *their own* college, never the platform layer)                      |
| Admin       | Manage students, teachers, classes, exams, fees, attendance, promotions, reports — and type / upload / update / delete the college-wide notifications |
| Teacher     | The [teacher portal](#teacher-portal): own dashboard, own timetable, assigned classes and students, mark attendance for assigned sections, lesson plans, homework, enter/submit exam marks, performance watchlist, class announcements, own leave and own salary — **no** staff management, college settings, fees, accounts, other teachers' HR, platform admin, or the college-wide dashboard |
| Accountant  | The [accountant portal](#accountant-portal) (44 permissions): collect fees, record other income and expenses, run payroll, cash/bank books, the double-entry ledger, fee defaulters & recovery, submit approval requests, the 10 financial reports, vouchers and receipts — **no** academic writes, user/role management, platform administration, financial deletes, or approving their own requests |
| Principal   | The [principal portal](#principal-portal) (59 permissions): the college-wide board (performance, attendance, results, money, signature queues), the people (students, teachers, staff & payroll), the teaching operation read-only (attendance, lesson plans, homework, exams, final results, report cards, risk alerts) and every decision that belongs to the chair — approves/rejects **financial approvals, payroll, staff leave, admissions, transfers, withdrawals and promotion batches**, plus the read-only [examination controller](#examination-controller-portal) view (exams, date sheets, award sheets, grades, final results, report cards) — **no** academic writes, **no** fee collection, **no** settings changes of their own, **no** users/roles or platform admin, and **no** `approve_result` / `update_grade` |
| Registrar   | The [registrar portal](#registrar-portal) (38 permissions): admission inquiries, the 5-step admission workflow, student records and their change history, parents/guardians and family logins, class & section allocation within capacity, document verification, ID cards, read-only attendance/fee status, transfer & withdrawal requests (**submit-only**), leaving certificates after authorization, and the 10 admission reports — **no** fee collection or fee structure, salaries, teacher records, college settings, user management, promotions/approvals of their own, or other colleges' data |
| Examiner    | The [examination controller portal](#examination-controller-portal) (28 permissions): create/edit exams, draft & publish date sheets, monitor marks entry, generate/verify award sheets across sections, compile results, **approve** results, manage the grading scale, print report cards and exam reports — **no** exam/result deletes, `publish_exam`, fee or salary data, users/roles, college settings, promotions, admissions, or other colleges' data |
| Receptionist | The [receptionist portal](#receptionist-portal) (28 permissions): the visitor/gate log, phone-call log, appointment book and parent inquiries, the shared admission-inquiry front door (record/update/convert/submit drafts), student & parent lookup for the phone, and read-only notices/announcements/notifications — **no** admission approvals, student/parent creation, fee or salary data, users/roles, college settings, promotions, exams, or other colleges' data |
| Transport Manager | The [transport manager portal](#transport-manager-portal) (15 permissions): routes & stops, vehicles, drivers, student allocations with seat capacity, vehicle maintenance records, the daily bus attendance sheet, the transport-fee schedule, and read-only notices/notifications — **no** fee collection, salary data, users/roles, college settings, promotions, approval workflows, exams, or other colleges' data |
| Librarian | The [librarian portal](#librarian-portal) (20 permissions): the book catalog and its categories, copy inventory, issuing & returns, the overdue list, the fine book, student/staff borrowing history, and read-only notices/announcements/notifications — **no** fee collection, salary data, users/roles, college settings, promotions, approvals, exams, or other colleges' data |
| Student     | Own profile, own homework, own leave, own attendance, own results, own timetable, own fees, and read-only college notifications — nothing else |
| Parent      | The family portal: profile + their children, read-only college notifications, children's homework, apply/cancel leave for a child, children's attendance, results, timetable and fees — nothing outside their own children |

The sidebar navigation adapts based on the logged-in user's role.

---

## Tech Stack

| Layer      | Technology                                                  |
|------------|-------------------------------------------------------------|
| Backend    | Python 3.12, FastAPI, SQLAlchemy, Alembic, Pydantic         |
| Database   | PostgreSQL (psycopg + asyncpg)                              |
| Frontend   | Next.js 16, React 19, TypeScript, Tailwind CSS v4           |
| Auth       | JWT (access + refresh tokens), bcrypt password hashing      |
| Data       | TanStack React Query, Axios, React Hook Form + Zod          |
| Charts     | Recharts                                                    |
| PDF        | ReportLab (fee receipts)                                    |
| Excel      | OpenPyXL (award sheet import/export)                        |

---

## Environment Variables

Key variables in `backend/.env`:

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | Sync PostgreSQL connection | `postgresql+psycopg://postgres:<password>@localhost:5432/college_db` |
| `ASYNC_DATABASE_URL` | Async PostgreSQL connection | `postgresql+asyncpg://postgres:<password>@localhost:5432/college_db` |
| `SECRET_KEY` | JWT signing key | `change-this-to-a-very-long-secret-key-in-production` |
| `ALGORITHM` | JWT algorithm | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token expiry | `30` |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Refresh token expiry | `7` |
