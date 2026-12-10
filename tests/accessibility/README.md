# Accessibility scans (#168)

WCAG 2.1 level A and AA checks of the Streamlit app (`streamlit_app/`), run with
[axe-core](https://github.com/dequelabs/axe-core) in Chromium through Playwright. They run in their own CI job,
`accessibility` in `.github/workflows/quality-gate.yml`, and nowhere else: the integration job runs with
`-m "not accessibility"`.

The React frontend (`csv-table-hub-main`) is no longer scanned. Its scans, its Vite dev server and its Node setup left
this job in plan step 4 (#257), and its recorded violations went with them. Its unit tests run in the `frontend` job
until the folder is deleted.

## Run them

```bash
pip install -r requirements-a11y.txt
python -m playwright install chromium

python -m pytest tests/accessibility -v        # or: make test-accessibility
```

The scans start `streamlit run app.py` themselves on a free port and stop it afterwards. Missing Playwright, Chromium
or Streamlit fails the run with the command to fix it; it is never a skip.

| Variable | Effect |
|---|---|
| `A11Y_CHROMIUM_PATH` | Use this Chromium instead of the one `playwright install` fetched |
| `A11Y_REPORT_DIR` | Write one JSON file per scenario with every violation axe-core found (CI uploads these as the `accessibility-report` artifact) |

## What is scanned

The app runs in a real `streamlit run` and calls the API from its Python server, so the API is stubbed in
`stub_api.py` and served over local HTTP (`stub_api_url` in `conftest.py`); the app is started with `API_URL` pointing
at it. No database, no API process. Each test signs in through the real form (any password except
`stub_api.STREAMLIT_PASSWORD` is refused) and navigates with the sidebar. A backend-only change cannot alter what is
scanned, and the job needs no PostgreSQL service.

Each `test_streamlit_*` test is one page state; its name says which. Each waits for content that proves the page
rendered before it scans, because a sign-in page or an error screen would otherwise scan clean and pass for the wrong
reason.

Not covered: dark mode, mobile widths, keyboard-only flows (axe-core checks markup, not whether a task can be
completed). `st.dataframe` draws on a canvas, so axe cannot see inside grids: those are scanned around, not within.
Keyboard and screen-reader access to them needs a manual check.

## Known violations

A scan that fails on any violation would keep the job red until every one is fixed, and a job that is always red gets
ignored. So `known_violations.json` records what is wrong now, per scenario and rule with an element count, and each
scan fails on a **change**:

* a rule that fails where it is not recorded, or on more elements than recorded: **fails** (a regression);
* a recorded rule that no longer fails: **fails** until its entry is deleted, so the list can only get shorter. The
  message names the entry;
* fewer elements than recorded: reported only. Lower the number when convenient.

Today the list is empty: the Streamlit app has no recorded violations. `st.caption` draws the text colour at about 60%
opacity, so `streamlit_app/.streamlit/config.toml` sets a darker light-theme `textColor` to keep captions above WCAG's
4.5:1.

To see the whole picture, set `A11Y_REPORT_DIR` and read the JSON, or run with `-s` to print what is known.
