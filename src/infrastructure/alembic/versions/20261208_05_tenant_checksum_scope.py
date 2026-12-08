"""Isolate knowledge checksum uniqueness by tenant without changing stored rows.

Revision ID: 20261208_05
Revises: 20261115_04
"""
from alembic import op
import sqlalchemy as sa

revision = "20261208_05"
down_revision = "20261115_04"
branch_labels = None
depends_on = None

TABLE = "knowledge_documents"
OLD_INDEX = "ix_knowledge_checksum_scope"
NO_TENANT_INDEX = "ix_knowledge_checksum_no_tenant"
TENANT_INDEX = "ix_knowledge_checksum_tenant"


def upgrade() -> None:
    # The existing stricter index ensures both new unique indexes can be built.
    # Keep uniqueness enforced throughout the change.
    op.create_index(NO_TENANT_INDEX, TABLE, ["owner_id", "audience", "checksum"],
                    unique=True, postgresql_where=sa.text("tenant_id IS NULL"),
                    sqlite_where=sa.text("tenant_id IS NULL"))
    op.create_index(TENANT_INDEX, TABLE, ["owner_id", "audience", "tenant_id", "checksum"],
                    unique=True, postgresql_where=sa.text("tenant_id IS NOT NULL"),
                    sqlite_where=sa.text("tenant_id IS NOT NULL"))
    op.drop_index(OLD_INDEX, table_name=TABLE)


def downgrade() -> None:
    # Reinstating the old cross-tenant constraint may be impossible after new
    # documents have been ingested. Refuse rather than deleting or merging rows.
    duplicate = op.get_bind().execute(sa.text(
        "SELECT 1 FROM knowledge_documents WHERE checksum IS NOT NULL "
        "GROUP BY owner_id, audience, checksum HAVING COUNT(*) > 1 LIMIT 1"
    )).scalar()
    if duplicate is not None:
        raise RuntimeError("Cannot downgrade checksum scope: cross-tenant duplicates exist")
    op.create_index(OLD_INDEX, TABLE, ["owner_id", "audience", "checksum"], unique=True)
    op.drop_index(TENANT_INDEX, table_name=TABLE)
    op.drop_index(NO_TENANT_INDEX, table_name=TABLE)
