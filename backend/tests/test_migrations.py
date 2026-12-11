from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect

BACKEND_DIR = Path(__file__).parents[1]


def test_migration_revision_ids_fit_alembic_version_column() -> None:
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    revisions = ScriptDirectory.from_config(config).walk_revisions()

    assert all(len(revision.revision) <= 32 for revision in revisions)


def test_initial_schema_matches_models_and_downgrades(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    database_path = tmp_path / "migrations.sqlite"
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{database_path}")
    config = Config(str(BACKEND_DIR / "alembic.ini"))

    command.upgrade(config, "head")

    engine = create_engine(f"sqlite:///{database_path}")
    try:
        inspector = inspect(engine)
        assert set(inspector.get_table_names()) - {"alembic_version"} == {
            "audit_events",
            "auth_login_throttles",
            "auth_sessions",
            "courses",
            "current_academic_period",
            "report_card_batches",
            "report_cards",
            "users",
        }
        user_columns = {column["name"] for column in inspector.get_columns("users")}
        assert user_columns == {
            "id",
            "name",
            "username",
            "password_hash",
            "is_super_user",
            "is_first_password_changed",
            "is_deleted",
        }
        assert "user_course_assignments" not in inspector.get_table_names()
    finally:
        engine.dispose()

    command.downgrade(config, "base")

    engine = create_engine(f"sqlite:///{database_path}")
    try:
        assert set(inspect(engine).get_table_names()) <= {"alembic_version"}
    finally:
        engine.dispose()
