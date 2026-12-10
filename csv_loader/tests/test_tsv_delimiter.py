"""#355: a .tsv is read tab-separated and the job is saved with delimiter "\\t"; a .csv is unchanged.

Before the fix, the file was read with the comma separator and the job was saved with delimiter ",", so a three-column
TSV loaded as one text column and the job reported success.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import auto_migrate  # noqa: E402
from src.config import load_jobs  # noqa: E402


class _Reporter:
    def write_summary(self):
        pass


@pytest.mark.parametrize(
    ("suffix", "text", "expected"),
    [
        (".tsv", "a\tb\tc\n1\t2\t3\n4\t5\t6\n", "\t"),
        (".csv", "a,b,c\n1,2,3\n4,5,6\n", ","),
    ],
)
def test_the_file_is_read_with_its_separator_and_the_job_saves_it(tmp_path, monkeypatch, suffix, text, expected):
    input_dir = tmp_path / "input_data"
    input_dir.mkdir()
    config = tmp_path / "config.yaml"
    config.write_text("jobs:\n", encoding="utf-8")
    source = input_dir / f"people{suffix}"
    source.write_text(text, encoding="utf-8")

    created = []
    monkeypatch.setattr(auto_migrate, "INPUT_DIR", input_dir)
    monkeypatch.setattr(auto_migrate, "CONFIG_PATH", config)
    monkeypatch.setattr(auto_migrate, "job_exists_in_config", lambda name: False)  # not under test
    monkeypatch.setattr(auto_migrate, "load_db_config", lambda: object())
    monkeypatch.setattr(auto_migrate, "create_table", lambda sql, db: created.append(sql))
    import src.migrator
    import src.reporting

    monkeypatch.setattr(src.migrator, "run_job", lambda job, db, reporter, promote: True)
    monkeypatch.setattr(src.reporting, "Reporter", _Reporter)

    rc = auto_migrate.auto_migrate(source)
    assert rc == 0

    schema_sql = created[0]
    for col in ("a", "b", "c"):  # three columns, not one
        assert re.search(rf"(?m)^    {col} ", schema_sql), schema_sql

    saved = load_jobs(config)
    assert len(saved) == 1
    assert saved[0].delimiter == expected
