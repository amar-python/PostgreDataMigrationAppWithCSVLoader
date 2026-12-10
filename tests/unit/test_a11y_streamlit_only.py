"""The accessibility job scans the Streamlit app and nothing else (plan step 4, #257).

The React frontend (csv-table-hub-main) is being replaced. Its scans, its Vite dev server and its Node setup leave the
accessibility job here; React's own unit tests keep running in the `frontend` job until the folder is deleted, so
nothing React-side loses its last test before then. Static checks only: no browser, no network.
"""

import json
import re
from pathlib import Path

import pytest
import yaml

pytestmark = [pytest.mark.unit, pytest.mark.regression]

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = yaml.safe_load((ROOT / ".github/workflows/quality-gate.yml").read_text(encoding="utf-8"))
A11Y_DIR = ROOT / "tests" / "accessibility"
SCAN_FILE = (A11Y_DIR / "test_accessibility.py").read_text(encoding="utf-8")


def _steps(job: str) -> list[dict]:
    return WORKFLOW["jobs"][job]["steps"]


def _text(job: str) -> str:
    return "\n".join(f"{s.get('name', '')}\n{s.get('uses', '')}\n{s.get('run', '')}" for s in _steps(job))


def test_the_accessibility_job_has_no_node_and_no_npm():
    text = _text("accessibility")
    assert "setup-node" not in text and "npm" not in text and "vitest" not in text
    assert "csv-table-hub-main" not in json.dumps(WORKFLOW["jobs"]["accessibility"])


def test_the_accessibility_job_still_installs_the_locked_dependencies_and_a_browser():
    text = _text("accessibility")
    assert "pip install --require-hashes -r requirements-a11y.lock" in text
    assert "playwright install" in text
    assert "--markers accessibility --strict" in text


def test_react_unit_tests_run_in_the_frontend_job_instead():
    steps = _steps("frontend")
    runs = [s.get("run", "") for s in steps]
    assert "npm test" in runs, "vitest must keep running somewhere until the React app is deleted"
    assert runs.index("npm test") > runs.index("npm ci"), "tests run after the install"


def test_every_scan_is_a_streamlit_scan():
    names = re.findall(r"^def (test_\w+)\(", SCAN_FILE, re.M)
    assert names and all(n.startswith("test_streamlit_") for n in names), [
        n for n in names if not n.startswith("test_streamlit_")
    ]


def test_nothing_in_the_scan_folder_starts_or_names_the_react_app():
    for path in A11Y_DIR.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        for needle in ("csv-table-hub-main", "npm", "Vite", "vite", "open_page", "seed_script"):
            assert needle not in text, f"{path.name} still mentions {needle!r}"


def test_the_recorded_violations_are_all_streamlit_ones():
    entries = json.loads((A11Y_DIR / "known_violations.json").read_text(encoding="utf-8"))["violations"]
    assert all(e["scenario"].startswith("streamlit_") for e in entries), [
        e["scenario"] for e in entries if not e["scenario"].startswith("streamlit_")
    ]


def test_a_react_change_no_longer_selects_the_accessibility_scans():
    source = (ROOT / "scripts" / "select_tests.py").read_text(encoding="utf-8")
    assert '"csv-table-hub-main/src/"' not in source
