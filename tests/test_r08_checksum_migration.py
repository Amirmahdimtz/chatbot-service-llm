"""Checksum scope migration, including NULL tenant and safe downgrade refusal."""
from datetime import datetime, timezone
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import MetaData, Table, create_engine, inspect, select
from sqlalchemy.exc import IntegrityError


def test_checksum_scope_migration_preserves_rows_and_enforces_uniqueness(tmp_path, monkeypatch):
    db = tmp_path / "r08_checksum.sqlite"
    monkeypatch.setenv("ENV_TYPE", "development")
    monkeypatch.setenv("CHATBOT_DATABASE_URL", "sqlite+aiosqlite:///" + db.as_posix())
    config = Config("src/infrastructure/alembic/alembic.ini")
    command.upgrade(config, "20261115_04")
    engine = create_engine("sqlite:///" + db.as_posix())
    try:
        table = Table("knowledge_documents", MetaData(), autoload_with=engine)
        now = datetime.now(timezone.utc)

        def insert(tenant, audience, checksum):
            identifier = str(uuid4())
            with engine.begin() as conn:
                conn.execute(table.insert().values(
                    id=identifier, owner_id="synthetic-r08", tenant_id=tenant, audience=audience,
                    title="Synthetic", source_type="txt", language="fa", status="approved",
                    version=1, checksum=checksum, created_at=now, updated_at=now,
                    published=False, processing_state=False,
                ))
            return identifier

        previous = insert("tenant-a", "internal", "a" * 64)
        public = insert(None, "public", "b" * 64)
        command.upgrade(config, "head")
        with engine.connect() as conn:
            assert set(conn.scalars(select(table.c.id))) == {previous, public}
        indexes = {item["name"] for item in inspect(engine).get_indexes(table.name)}
        assert "ix_knowledge_checksum_scope" not in indexes
        assert {"ix_knowledge_checksum_no_tenant", "ix_knowledge_checksum_tenant"} <= indexes
        second = insert("tenant-b", "internal", "a" * 64)
        with pytest.raises(IntegrityError):
            insert("tenant-a", "internal", "a" * 64)
        with pytest.raises(IntegrityError):
            insert(None, "public", "b" * 64)
        with pytest.raises(RuntimeError, match="cross-tenant duplicates exist"):
            command.downgrade(config, "20261115_04")
        with engine.connect() as conn:
            assert set(conn.scalars(select(table.c.id))) == {previous, public, second}
        assert {"ix_knowledge_checksum_no_tenant", "ix_knowledge_checksum_tenant"} <= {
            item["name"] for item in inspect(engine).get_indexes(table.name)
        }
    finally:
        engine.dispose()
