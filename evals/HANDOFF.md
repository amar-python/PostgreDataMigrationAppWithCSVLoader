# Hand-off summary — evals/ package

> **Status update — 2026-09-10.** Tiers **E** and **X** are no longer deferred:
> both are implemented and have executing scenarios. The text below is preserved
> as the record of what was planned at the time and is **not** a description of
> current state. Affected lines are marked inline.
>
> - **Tier E** — implemented. `evals/datasets/tier_e/01_envs_have_identical_structure`.
>   Runs in the `integration-postgres` CI job. Closes VCRM BR-01. Scenario
>   `02_empty_schema_is_detected` is its negative control: it shows 01 can see a deploy
>   that wrote nothing.
> - **Tier X** — implemented. `evals/datasets/tier_x/01_sqlite_schema_structure`.
>   Deliberately **not** in CI per [ADR-0001](../docs/adr/0001-postgresql-first.md)
>   (PostgreSQL first); run it with `make evals-engines`.
> - **Tier D** — still deferred. Unchanged.
>
> Current tier registrations live in `runner.TIER_RUNNERS`: `p, i, s, e, x`.


**Date:** 2026-05-26
**Scope this round:** PostgreSQL only (Tiers P + I + S). MariaDB / SQLite / etc. deferred.

## What was delivered

| File / folder | What it is |
|--------------|-----------|
| `evals/PLAN.md` | Scope, folder layout, tiering, phases |
| `evals/FAILURE_MODES.md` | 29 catalogued failure modes; all 22 Tier P modes now covered |
| root `README.md` + `evals/USAGE.md` | How to run; CLI flags; exit codes |
| `evals/runner.py` | Single-file scenario discovery + diff engine + JSON report writer (606 lines) |
| `evals/datasets/tier_p/01-23/` | 23 CSV scenarios (happy + empty + malformed + unicode + generated edge cases) |
| `evals/datasets/tier_i/01_deploy_dev_twice/` | Idempotency scenario (NOTES only; runner drives the work) |
| `evals/datasets/tier_s/01_fresh_deploy_then_all_tests_pass/` | SQL-suite integration scenario |
| `evals/expected/tier_p/*.json` | 23 expected-outcome files |
| `evals/expected/tier_i/01_deploy_dev_twice.json` | Expected outcome (exit codes + row-count parity) |
| `evals/expected/tier_s/01_fresh_deploy_then_all_tests_pass.json` | Expected outcome (159/159 + ALL TESTS PASSED; `min_total_assertions: 159`, kept equal to the suite's count by `tests/unit/test_tier_s_threshold.py`, #303) |
| `evals/reports/` | Auto-created at runtime; one folder per run with `summary.json` |

## What was executed

| Tier | Result | Notes |
|------|--------|-------|
| **P** (23 scenarios) | **23 PASS / 0 FAIL** | Executed locally against the real `build/csv/validator.py` |
| **I** (1 scenario)   | **SKIP** | No PostgreSQL in the sandbox — clean skip with diagnostic |
| **S** (1 scenario)   | **SKIP** | Same |

Latest local run report: `evals/reports/20260531T094230Z-223fa5/summary.json`

## What you should do next (in order)

### 1. Verify Tier P on your machine

```powershell
cd "$env:USERPROFILE\OneDrive\Desktop\Migration using ai\PostgreDataMigrationAppWithCSVLoader"
python evals\runner.py
```

Expect: `total: 23, passed: 23, failed: 0, skipped: 0` and exit code 0.

### 2. Run Tier I + S against your local PostgreSQL

```powershell
cd "$env:USERPROFILE\OneDrive\Desktop\Migration using ai\PostgreDataMigrationAppWithCSVLoader"
# Make sure libpq vars are set or peer auth works:
#   $env:PGHOST = 'localhost'
#   $env:PGUSER = 'postgres'
#   $env:PGPASSWORD = '...'
python evals\runner.py --tiers p,i,s
```

Expect with PostgreSQL available: 23 P pass, 1 I pass, 1 S pass = **25 / 25**.

If Tier I fails on the row-count parity, check the `actual.row_counts_first` vs
`actual.row_counts_second` in `summary.json` — that pinpoints the table whose seed
inserts aren't using `ON CONFLICT DO NOTHING`.

If Tier S fails, the runner captures the last 2 KB of the suite's stdout in
`actual.stdout_tail` — that almost always pinpoints which assertion failed.

### 3. Archive the workspace cruft

The parent folder `Migration using ai\` still contains my earlier Python demo
(`src/`, `tests/`, `evals/` at root, `config.yaml`, etc.) that has nothing to do
with `PostgreDataMigrationAppWithCSVLoader`. A cleanup script is ready:

```powershell
cd "$env:USERPROFILE\OneDrive\Desktop\Migration using ai"
.\cleanup_workspace.ps1            # preview (dry run)
.\cleanup_workspace.ps1 -Apply     # commit the moves
```

Everything is **moved** to `_archive_demo\` (not deleted). Reversible by drag-back.
`PostgreDataMigrationAppWithCSVLoader\` is on the never-touch list.

### 4. (Optional) Wire evals into CI

Your existing GitHub Actions workflow `python-validator-tests.yml` only runs
the Python unit tests in `tests/`. To add the 23 Tier P evals:

Add to the workflow:

```yaml
    - name: Run Tier P evals
      run: python evals/runner.py --tiers p
      working-directory: PostgreDataMigrationAppWithCSVLoader
```

Tier I and S can be added when you have PostgreSQL in your CI runner.

## What's deferred to a later round

| Item | Why deferred |
|------|--------------|
| ~~Tier X — cross-DB schema equivalence (MariaDB / SQLite / Teradata)~~ **Built 2026-09-10 (SQLite)** | Originally: you explicitly said "ignore them for now". Now: SQLite scenario exists; deferred from CI by ADR-0001, which records the same intent as a formal decision |
| ~~Tier E — cross-environment (Dev/Test/Staging/Prod) structural parity~~ **Built 2026-09-10** | Originally: not needed until you ship beyond Dev. Now: implemented and running in the `integration-postgres` job |
| Tier D — extended domain-rule evals beyond suite 05 | Existing 159 assertions already cover the high-value rules |
| Performance / scale (1M+ rows) | Would need a fixture generator — separate round |
| AI-assisted anomaly detection | Out of scope for deterministic evals |
| Single-field >128 KB | Current eval covers 50KB; larger-than-default `csv` field-size behavior remains future scope |

Catalogued in `FAILURE_MODES.md` so they're not lost.

## File counts

| Category | Count |
|----------|-------|
| Markdown docs (root README, PLAN, FAILURE_MODES, USAGE, HANDOFF) | 5 |
| Python (`runner.py`) | 1 |
| CSV input fixtures | 20 (scenarios 19, 20, 22, and 23 are generated/no-input scenarios) |
| Expected JSON files | 25 |
| Scenario note/TXT files | 4 |
| **Total files created** | **55** |

## Open items

Nothing blocking. If you want me to take the next step, ask for:

- "extend Tier P to N more scenarios" (e.g. RTL, very-long-row, latin-1)
- ~~"add Tier X — cross-DB equivalence" once you have other DB engines installed~~ — the SQLite scenario is built; the remaining work is DDL parity per engine, tracked in `../docs/ENGINE_PARITY_TODO.md`
- "wire the evals into the GitHub Actions workflow"
- "build a sample-data generator that produces 100 K / 1 M row CSVs for perf"
