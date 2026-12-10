"""Origin tag on the mutable T&E tables, so test-created rows can be removed (#test-cleanup).

Adds ``origin`` to the twelve mutable T&E tables in each tenant schema. The column
default is the session setting ``te.origin`` when it is set, otherwise ``'app'``.
The API connects with ``te.origin = test`` only when the TE_WRITE_ORIGIN environment
variable is set, which only the test process does. Rows written by the running app
are therefore tagged ``app`` and are never removed by the test cleanup.

The append-only tables (uploads, audit_log and the rest in api/db.py APPEND_ONLY) are
not changed. Their test-created rows accumulate by design.

Idempotent: a tenant that already has the column is left as it is. The column
definition must match build/te_core_schema.sql byte for byte in meaning, because
tests/system/test_tenant_te_migrations.py compares a migrated tenant with the template.

Revision ID: te0003
Revises: te0002
Create Date: 2026-12-01
"""

from psycopg2 import sql

from alembic import op

revision = "te0003"
down_revision = "te0002"
branch_labels = None
depends_on = None

MUTABLE_TABLES = (
    "organisations",
    "personnel",
    "test_programs",
    "temp_documents",
    "test_phases",
    "requirements",
    "test_cases",
    "vcrm_entries",
    "test_events",
    "test_results",
    "defect_reports",
    "evidence_artifacts",
)

_ORIGIN_DEFINITION = (
    "TEXT NOT NULL "
    "DEFAULT COALESCE(NULLIF(current_setting('te.origin', true), ''), 'app') "
    "CHECK (origin IN ('app','test'))"
)


def _schema() -> str:
    return op.get_context().opts["version_table_schema"]


def upgrade() -> None:
    schema = _schema()
    cur = op.get_bind().connection.cursor()
    for table in MUTABLE_TABLES:
        cur.execute(
            sql.SQL("ALTER TABLE {}.{} ADD COLUMN IF NOT EXISTS origin " + _ORIGIN_DEFINITION).format(
                sql.Identifier(schema), sql.Identifier(table)
            )
        )


def downgrade() -> None:
    schema = _schema()
    cur = op.get_bind().connection.cursor()
    for table in MUTABLE_TABLES:
        cur.execute(
            sql.SQL("ALTER TABLE {}.{} DROP COLUMN IF EXISTS origin").format(
                sql.Identifier(schema), sql.Identifier(table)
            )
        )
