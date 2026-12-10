"""#353: names and types from a CSV must not be able to change the CREATE TABLE statement.

Before the fix, names went into an f-string unchecked, and a failed CREATE printed "Table may already exist" and
carried on to register a job for a table that was never created.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import auto_migrate  # noqa: E402


def _col(name: str, col_type: str = "text", **extra) -> dict:
    return {"db_column": name, "type": col_type, "nullable": True, **extra}


def test_a_plain_table_builds_a_create_without_if_not_exists():
    sql = auto_migrate.generate_schema_sql("users", [_col("id", "integer"), _col("email", "text", max_length=80)], "id")
    assert sql.startswith("CREATE TABLE users (")
    assert "IF NOT EXISTS" not in sql
    assert "    id INTEGER PRIMARY KEY" in sql
    assert "    email VARCHAR(80)" in sql


@pytest.mark.parametrize("bad", ["users; DROP TABLE accounts", 'users"', "Users", "1users", "a b", ""])
def test_a_table_name_that_is_not_a_plain_identifier_is_refused(bad):
    with pytest.raises(ValueError):
        auto_migrate.generate_schema_sql(bad, [_col("id", "integer")], "id")


@pytest.mark.parametrize("bad", ['id", "x', "id);--", "Id", "id name"])
def test_a_column_name_that_is_not_a_plain_identifier_is_refused(bad):
    with pytest.raises(ValueError):
        auto_migrate.generate_schema_sql("users", [_col(bad, "integer")], bad)


def test_an_unknown_type_is_refused_instead_of_pasted_into_the_sql():
    with pytest.raises(ValueError, match="unknown type"):
        auto_migrate.generate_schema_sql("users", [_col("id", "integer"), _col("blob", "bytea; DROP TABLE x")], "id")


@pytest.mark.parametrize("bad", ["12", 0, -3, 10_485_761, "80); DROP TABLE x; --"])
def test_a_string_length_must_be_a_sensible_integer(bad):
    with pytest.raises(ValueError, match="max_length"):
        auto_migrate.generate_schema_sql("users", [_col("id", "integer"), _col("email", "text", max_length=bad)], "id")


# --- #353: what happens when CREATE TABLE fails --------------------------------------------------------------------
# Everything outside the create step is stubbed, so nothing touches the repo's input_data/ or config.yaml.


@pytest.fixture
def stubbed_run(tmp_path, monkeypatch):
    input_dir = tmp_path / "input_data"
    input_dir.mkdir()
    csv = input_dir / "people.csv"
    csv.write_text("id,name\n1,Ann\n2,Bo\n", encoding="utf-8")
    appended = []
    monkeypatch.setattr(auto_migrate, "INPUT_DIR", input_dir)
    monkeypatch.setattr(auto_migrate, "load_db_config", lambda: object())
    monkeypatch.setattr(auto_migrate, "job_exists_in_config", lambda name: False)
    monkeypatch.setattr(auto_migrate, "config_relative", lambda p: str(p))
    monkeypatch.setattr(auto_migrate, "append_job_to_config", lambda *a, **k: appended.append(a))
    return csv, appended, monkeypatch


def test_a_table_that_already_exists_is_reused_and_the_job_continues(stubbed_run, capsys):
    import psycopg2.errors

    csv, appended, monkeypatch = stubbed_run

    def dup(sql, db):
        raise psycopg2.errors.DuplicateTable('relation "people" already exists')

    monkeypatch.setattr(auto_migrate, "create_table", dup)
    rc = auto_migrate.auto_migrate(csv)
    out = capsys.readouterr().out
    assert "already exists — using it" in out
    assert "could not create table" not in out
    assert len(appended) == 1  # step 4 ran: the job was registered
    assert rc == 1  # step 5 then finds no job in the stubbed config; the create error path itself is not the reason


def test_any_other_create_failure_stops_the_job_before_it_is_registered(stubbed_run, capsys):
    csv, appended, monkeypatch = stubbed_run

    def boom(sql, db):
        raise RuntimeError("permission denied for schema te")

    monkeypatch.setattr(auto_migrate, "create_table", boom)
    rc = auto_migrate.auto_migrate(csv)
    out = capsys.readouterr().out
    assert rc == 1
    assert "ERROR: could not create table 'people': permission denied for schema te" in out
    assert appended == []  # step 4 never ran
    assert "[4/5]" not in out
