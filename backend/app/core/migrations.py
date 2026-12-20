"""Idempotent schema patches for the centralized user & role management module.

`Base.metadata.create_all` only creates missing TABLES - it never adds a
column or drops a constraint on an existing one. Every statement here is
safe to run on any install, any number of times, and is executed from BOTH
the FastAPI lifespan (`_ensure_schema_migrations`) and `seed.py`, so a fresh
seeding never needs a server boot first.
"""
from sqlalchemy import Engine, text

RBAC_STATEMENTS: tuple[str, ...] = (
    # Temporary passwords: a new/reset staff login must change its password
    # before it can use any data endpoint.
    'ALTER TABLE "users" ADD COLUMN IF NOT EXISTS must_change_password BOOLEAN NOT NULL DEFAULT FALSE',
    # College-owned (custom) roles live beside the built-in ones (NULL college).
    'ALTER TABLE "roles" ADD COLUMN IF NOT EXISTS college_id INTEGER REFERENCES colleges(id) ON DELETE CASCADE',
    # Name uniqueness moves from a table-wide constraint to per-scope indexes:
    # one "Teacher" per built-in set, and each college may own its own
    # "Exam Officer" without clashing with another tenant's.
    'ALTER TABLE "roles" DROP CONSTRAINT IF EXISTS roles_name_key',
    'CREATE UNIQUE INDEX IF NOT EXISTS uq_roles_system_name ON roles (name) WHERE college_id IS NULL',
    'CREATE UNIQUE INDEX IF NOT EXISTS uq_roles_college_name ON roles (name, college_id) WHERE college_id IS NOT NULL',
    # Job title on the staff record (Employees module).
    'ALTER TABLE "teachers" ADD COLUMN IF NOT EXISTS designation VARCHAR(80)',
    # Multi-role: mirror every primary role into user_roles so the resolver
    # has a single source of truth (idempotent - only users with NO roles yet).
    """
    INSERT INTO user_roles (user_id, role_id)
    SELECT u.id, u.role_id
    FROM users u
    WHERE u.role_id IS NOT NULL
      AND NOT EXISTS (SELECT 1 FROM user_roles ur WHERE ur.user_id = u.id)
    ON CONFLICT DO NOTHING
    """,
)


def ensure_rbac_schema(engine: Engine) -> None:
    """Apply the RBAC schema patches. Never raises: startup must not die on a
    permission hiccup - the next boot simply retries."""
    with engine.begin() as conn:
        for statement in RBAC_STATEMENTS:
            conn.execute(text(statement))
