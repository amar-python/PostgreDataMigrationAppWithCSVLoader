# Test data

Test data lives in files here, not in code. Each file is the source of truth for the data it describes.

| File | What it holds | Used by |
|---|---|---|
| `baseline/organisations.csv` | The organisations a seeded environment must hold after a reset (5 rows, from `build/te_seed_data.sql`). | `tests/run_tests.sh` pre-flight check. A mismatch stops the run before any suite executes. |

Rules:
- Regenerate a baseline file from a freshly reset environment, not by hand.
- The pre-flight check counts rows only. A changed seed must update the file in the same change.
- Test-created rows (`origin = 'test'`) are removed by `tests/run_tests.sh` before the suites run. App-written rows
  (`origin = 'app'`) are kept. To rebuild a sandbox database from scratch, use
  `build/deploy_all.sh --reset --yes dev` (or `test`). Reset is refused for staging and prod.

Not yet moved into files (inline in code or SQL): the system test CSV payloads in `tests/system/*.py` and the fixture
values in the SQL suites. That move needs your go-ahead; see `prompts/unexecuted/`.
