"""CI quality gate structure tests — verify workflow correctness offline.

Validates that quality-gate.yml has the expected jobs, steps, and
configuration. Catches accidental removals or misconfigurations before
they reach CI. No database or network required.
"""

import re
import sys
import unittest
from pathlib import Path

import pytest
import yaml

pytestmark = [pytest.mark.unit, pytest.mark.regression]

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github" / "workflows" / "quality-gate.yml"
GAP_ANALYSIS = ROOT / "docs/GAP_ANALYSIS.md"


def _load_workflow() -> dict:
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))


class TestQualityGateStructure(unittest.TestCase):
    """quality-gate.yml must define all three expected jobs."""

    @classmethod
    def setUpClass(cls):
        if not WORKFLOW.exists():
            raise AssertionError(f"Workflow file not found: {WORKFLOW}")
        cls.wf = _load_workflow()
        cls.jobs = cls.wf.get("jobs", {})

    def test_has_free_tier_job(self):
        self.assertIn("free-tier", self.jobs)

    def test_has_integration_postgres_job(self):
        self.assertIn("integration-postgres", self.jobs)

    def test_triggers_on_pull_request(self):
        # PyYAML parses the YAML key `on` as boolean True
        triggers = self.wf.get(True, self.wf.get("on", {}))
        self.assertIn("pull_request", triggers)

    def test_triggers_on_push_to_main(self):
        triggers = self.wf.get(True, self.wf.get("on", {}))
        push_branches = triggers.get("push", {}).get("branches", [])
        self.assertIn("main", push_branches)


# Jobs that only decide or gate (scripts/ci_changes.py, scripts/ci_gate.py): no Python setup, no installs, no artifacts.
# tests/unit/test_ci_parallel_jobs.py asserts they run nothing else.
PLUMBING_JOBS = {"changes", "integration-postgres"}

# Jobs that check the React frontend only (#329): Node, no Python, and nothing to keep (lint and tsc print to the log;
# the build output is checked by building it). They still need a checkout and an install.
NODE_ONLY_JOBS = {"frontend"}


class TestAllJobsHaveConsistentStructure(unittest.TestCase):
    """All jobs must have checkout; every job that runs code also python setup, dependencies and an artifact upload."""

    @classmethod
    def setUpClass(cls):
        if not WORKFLOW.exists():
            raise AssertionError(f"Workflow file not found: {WORKFLOW}")
        cls.jobs = _load_workflow().get("jobs", {})

    def _step_names(self, job_id: str) -> list[str]:
        return [s.get("name", "") for s in self.jobs[job_id].get("steps", [])]

    def test_all_jobs_have_checkout(self):
        for job_id in self.jobs:
            names = self._step_names(job_id)
            self.assertTrue(
                any("Checkout" in n for n in names),
                f"Job {job_id!r} missing Checkout step",
            )

    def test_all_jobs_have_python_setup(self):
        for job_id in set(self.jobs) - PLUMBING_JOBS - NODE_ONLY_JOBS:
            names = self._step_names(job_id)
            self.assertTrue(
                any("Setup Python" in n or "Python" in n for n in names),
                f"Job {job_id!r} missing Python setup step",
            )

    def test_all_jobs_have_artifact_upload(self):
        for job_id in set(self.jobs) - PLUMBING_JOBS - NODE_ONLY_JOBS:
            names = self._step_names(job_id)
            self.assertTrue(
                any("Upload" in n for n in names),
                f"Job {job_id!r} missing artifact upload step",
            )

    def test_the_node_only_jobs_set_up_node(self):
        for job_id in NODE_ONLY_JOBS:
            self.assertTrue(any("Setup Node" in n for n in self._step_names(job_id)), job_id)

    def test_all_jobs_install_dev_deps(self):
        for job_id in set(self.jobs) - PLUMBING_JOBS:
            names = self._step_names(job_id)
            self.assertTrue(
                any("Install" in n and "dep" in n.lower() for n in names),
                f"Job {job_id!r} missing install dev dependencies step",
            )


class TestAccessibilityJob(unittest.TestCase):
    """#168: the accessibility scans have their own job, and no other job collects them."""

    @classmethod
    def setUpClass(cls):
        cls.jobs = _load_workflow().get("jobs", {})

    def _run_text(self, job_id: str) -> str:
        return "\n".join(s.get("run", "") for s in self.jobs[job_id].get("steps", []))

    def test_has_accessibility_job_that_runs_only_the_accessibility_marker(self):
        self.assertIn("accessibility", self.jobs)
        self.assertIn("--markers accessibility", self._run_text("accessibility"))

    def test_accessibility_job_installs_a_browser_and_the_locked_dependencies_but_not_the_react_app(self):
        # It scans the Streamlit app (plan step 4, #257); tests/unit/test_a11y_streamlit_only.py has the rest.
        text = self._run_text("accessibility")
        self.assertIn("playwright install", text)
        self.assertNotIn("npm ci", text)
        self.assertIn("requirements-a11y.lock", text)

    def test_integration_jobs_exclude_accessibility_everywhere_they_run_the_tree(self):
        # The suite runs in the shards (through the accounting script) and the coverage run in its own job.
        self.assertIn('--markers "not accessibility"', self._run_text("integration-shards"))
        self.assertNotIn("pytest", self._run_text("coverage"), "the coverage job combines data; it runs no tests")

    def test_free_tier_markers_cannot_select_accessibility_tests(self):
        text = self._run_text("free-tier")
        self.assertNotIn("accessibility", text.split("--markers", 1)[1].splitlines()[0])


class TestGapAnalysisG2Accepted(unittest.TestCase):
    """G2 is accepted as out-of-scope, not closed.
    Checks the decision is recorded in docs/GAP_ANALYSIS.md.
    """

    @classmethod
    def setUpClass(cls):
        if not GAP_ANALYSIS.exists():
            raise AssertionError(f"docs/GAP_ANALYSIS.md not found: {GAP_ANALYSIS}")
        cls.content = GAP_ANALYSIS.read_text(encoding="utf-8")

    def test_g2_row_exists(self):
        found = any("| G2 |" in line for line in self.content.splitlines())
        self.assertTrue(found, "G2 row not found in docs/GAP_ANALYSIS.md")

    def test_g2_is_accepted_or_deferred(self):
        for line in self.content.splitlines():
            if "| G2 |" in line:
                lower = line.lower()
                self.assertTrue(
                    "accept" in lower or "defer" in lower, f"G2 row should be accepted/deferred, got: {line.strip()}"
                )
                return
        self.fail("G2 row not found in docs/GAP_ANALYSIS.md")

    def test_g2_section_exists(self):
        self.assertIn("### G2", self.content)

    def test_g2_is_not_marked_closed(self):
        self.assertNotIn(
            "G2 — Windows CI cannot host PostgreSQL (Closed)", self.content, "G2 should not say Closed — it is Accepted"
        )


class TestPipedPytestKeepsItsExitStatus(unittest.TestCase):
    """#275: `pytest ... | tail` takes `tail`'s exit status, so a failing run can pass the step.

    GitHub runs a `run:` block with `bash -e {0}`, which has no pipefail. A step that pipes pytest into
    anything has to set it (`set -o pipefail`), or choose `shell: bash`, which GitHub starts with `-eo pipefail`.
    """

    WORKFLOWS = ROOT / ".github" / "workflows"

    @staticmethod
    def pipes_pytest(run: str) -> bool:
        """True if a command line runs pytest and pipes it (a `||` is not a pipe; a `\\` continuation is one line)."""
        joined = re.sub(r"\\\n\s*", " ", run)
        return any("pytest" in line and re.search(r"(?<!\|)\|(?!\|)", line) for line in joined.splitlines())

    @staticmethod
    def keeps_status(run: str, step: dict, job: dict) -> bool:
        shell = step.get("shell") or (job.get("defaults", {}).get("run", {}).get("shell")) or ""
        return "pipefail" in run or shell == "bash"

    def test_the_detector_reads_continuations_and_ignores_or(self):
        piped = "python -m pytest tests/ \\\n  --cov=x \\\n  -q 2>&1 | tail -20\npython3 check.py"
        self.assertTrue(self.pipes_pytest(piped))
        self.assertFalse(self.pipes_pytest("python -m pytest tests/ -q || true"))
        self.assertFalse(self.pipes_pytest("python3 scripts/test_report.py --markers x --strict"))
        self.assertFalse(self.pipes_pytest("docker compose logs | tail -60"))

    def test_every_workflow_step_that_pipes_pytest_sets_pipefail(self):
        files = sorted(self.WORKFLOWS.glob("*.yml"))
        self.assertTrue(files, "no workflow files were found")
        offenders = []
        for path in files:
            for job_id, job in (yaml.safe_load(path.read_text(encoding="utf-8")).get("jobs") or {}).items():
                for step in job.get("steps", []):
                    run = step.get("run", "")
                    if self.pipes_pytest(run) and not self.keeps_status(run, step, job):
                        offenders.append(f"{path.name} / {job_id} / {step.get('name', '(unnamed)')}")
        self.assertEqual(
            offenders,
            [],
            "these steps pipe pytest without pipefail, so a failing run exits with the pipe's status and the "
            f"step goes green (#275): {offenders}",
        )


class TestCoverageIsMeasuredOneWay(unittest.TestCase):
    """#274, #278: CI, the Makefile and .coveragerc name the same scope, so they cannot drift apart again.

    CI measured `api/services`, the Makefile measured `build/csv` and `evals`, and nothing measured or gated the rest
    of the API or the Streamlit app. Now all three say the same four packages, with branch coverage, and all four have a
    floor (#304 added `build/csv` and `evals`, measured in child processes too).
    """

    SCOPE = {"api", "streamlit_app", "build/csv", "evals"}
    GATED = {"api", "streamlit_app", "build/csv", "evals"}
    MAKEFILE = ROOT / "Makefile"
    COVERAGERC = ROOT / ".coveragerc"

    @staticmethod
    def cov_scope(text: str) -> set[str]:
        return set(re.findall(r"--cov=([\w/.-]+)", text))

    def _ci_coverage_step(self) -> dict:
        steps = _load_workflow()["jobs"]["integration-shards"]["steps"]
        found = [s for s in steps if "--cov" in str((s.get("env") or {}).get("PYTEST_ADDOPTS", ""))]
        self.assertEqual(len(found), 1, "expected exactly one step that measures coverage in the shard job")
        return found[0]

    def test_ci_measures_the_whole_scope_with_branch_coverage(self):
        opts = self._ci_coverage_step()["env"]["PYTEST_ADDOPTS"]
        self.assertEqual(self.cov_scope(opts), self.SCOPE)
        self.assertIn("--cov-branch", opts)

    def test_the_makefile_measures_the_same_scope(self):
        text = self.MAKEFILE.read_text(encoding="utf-8")
        scope = re.search(r"^COVERAGE_SCOPE\s*:?=\s*(.*)$", text, re.M)
        self.assertIsNotNone(scope, "the Makefile has no COVERAGE_SCOPE")
        self.assertEqual(self.cov_scope(scope.group(1)), self.SCOPE)
        self.assertIn("--cov-branch", scope.group(1))
        self.assertEqual(self.cov_scope(text), self.SCOPE, "a --cov= outside COVERAGE_SCOPE would be a second scope")

    def test_coveragerc_names_the_same_scope(self):
        import configparser

        parser = configparser.ConfigParser()
        parser.read(self.COVERAGERC, encoding="utf-8")
        self.assertEqual({line.strip() for line in parser["run"]["source"].splitlines() if line.strip()}, self.SCOPE)
        self.assertEqual(parser["run"]["branch"].lower(), "true")

    def test_child_processes_are_measured_too(self):
        """#304: the validator and the evals runner mostly run as child processes; without this they read near 0 %."""
        import configparser

        parser = configparser.ConfigParser()
        parser.read(self.COVERAGERC, encoding="utf-8")
        patches = {p.strip() for p in parser["run"].get("patch", "").replace(",", "\n").splitlines() if p.strip()}
        self.assertIn("subprocess", patches)

    def test_only_the_gated_packages_have_floors_and_they_are_in_the_scope(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        try:
            import check_coverage_floors as gate
        finally:
            sys.path.pop(0)
        floors = {k.rstrip("/") for k in gate.PACKAGE_FLOORS}
        self.assertEqual(floors, self.GATED)
        self.assertLessEqual(floors, self.SCOPE)

    def test_ci_runs_the_floors_on_the_report_it_just_wrote(self):
        steps = _load_workflow()["jobs"]["coverage"]["steps"]
        run = "\n".join(s.get("run", "") for s in steps)
        report = re.search(r"coverage json -o (\S+)", run).group(1)
        self.assertIn(f"check_coverage_floors.py {report}", run)


class TestBrowserJob(unittest.TestCase):
    """#273: the browser tests (e2e/) run in CI, and are accounted for like every other test.

    They were run by hand: pytest.ini's testpaths is tests/, and scripts/test_report.py could only see that.
    """

    @classmethod
    def setUpClass(cls):
        cls.jobs = _load_workflow().get("jobs", {})

    def _run_text(self, job_id: str) -> str:
        return "\n".join(s.get("run", "") for s in self.jobs[job_id].get("steps", []))

    def test_there_is_a_browser_job(self):
        self.assertIn("browser", self.jobs)

    def test_it_runs_e2e_through_the_accounting_script_and_fails_on_a_skip(self):
        self.assertIn("scripts/test_report.py --paths e2e --strict", self._run_text("browser"))

    def test_it_has_what_the_tests_need(self):
        job = self.jobs["browser"]
        text = self._run_text("browser")
        self.assertIn("postgres", job.get("services", {}), "the tests need PostgreSQL")
        self.assertIn("deploy_all.sh dev", text, "the dev environment must be deployed before the tests start")
        self.assertIn("playwright install", text, "a browser")
        self.assertIn("npm ci", text, "the React app is built and served by the tests")
        self.assertEqual(job.get("env", {}).get("PGDATABASE"), "te_mgmt_dev")

    def test_no_other_job_runs_the_browser_tests(self):
        for job_id in self.jobs:
            if job_id != "browser":
                self.assertNotIn(
                    "e2e",
                    self._run_text(job_id).replace("e2e/", "").replace("Tier E", ""),
                    f"job {job_id!r} runs the browser tests",
                )

    def test_a_failure_leaves_screenshots_to_look_at(self):
        uploads = [s for s in self.jobs["browser"]["steps"] if "upload-artifact" in s.get("uses", "")]
        self.assertTrue(uploads)
        self.assertEqual(uploads[0].get("if"), "failure()")


if __name__ == "__main__":
    unittest.main()

if __name__ == "__main__":
    unittest.main()
