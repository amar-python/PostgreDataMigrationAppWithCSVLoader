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
