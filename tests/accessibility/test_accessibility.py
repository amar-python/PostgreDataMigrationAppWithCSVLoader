"""WCAG 2.1 A and AA scans of the Streamlit app's pages, with axe-core in Chromium (#168).

Run locally:   python -m pytest tests/accessibility -v
Needs:         pip install -r requirements-a11y.txt && python -m playwright install chromium
In CI:         the ``accessibility`` job of .github/workflows/quality-gate.yml, and only there;
               the integration job runs with ``-m "not accessibility"``.

Each test opens a page in a state worth checking, WAITS FOR CONTENT THAT PROVES THE PAGE
RENDERED (a sign-in page or an error screen would otherwise scan clean), and then scans.
Results are judged against known_violations.json; see README.md in this folder.
The React frontend is no longer scanned (plan step 4, #257).
"""

from __future__ import annotations

CSV = {"name": "people.csv", "mimeType": "text/csv", "buffer": b"id,name\n1,a\n2,b\n"}
TIMEOUT_MS = 15_000


def _shows(page, text: str):
    page.get_by_text(text, exact=False).first.wait_for(state="visible", timeout=TIMEOUT_MS)


# The stub is served over HTTP (conftest.stub_api_url); pages are reached through the sidebar.
# st.dataframe draws on a canvas, so axe cannot see inside grids (README.md).


def test_streamlit_sign_in_page(streamlit_page, scan):
    page = streamlit_page(sign_in=False)
    _shows(page, "Sign in")
    page.get_by_label("Tenant").wait_for(state="visible", timeout=TIMEOUT_MS)
    scan(page, "streamlit_sign_in")


def test_streamlit_sign_in_after_a_failed_attempt(streamlit_page, scan):
    from tests.accessibility.conftest import sign_in_as

    page = streamlit_page(sign_in=False)
    sign_in_as(page, "not-the-password")
    _shows(page, "Invalid tenant, username or password")
    scan(page, "streamlit_sign_in_failed")


def test_streamlit_home(streamlit_page, scan):
    page = streamlit_page()
    _shows(page, "Signed in as")
    scan(page, "streamlit_home")


def test_streamlit_upload_with_no_file_chosen(streamlit_page, scan):
    page = streamlit_page()
    page.get_by_role("link", name="Upload").click()
    page.get_by_role("heading", name="Upload").first.wait_for(state="visible", timeout=TIMEOUT_MS)
    scan(page, "streamlit_upload_empty")


def test_streamlit_review(streamlit_page, scan):
    page = streamlit_page()
    page.get_by_role("link", name="Review").click()
    # The first upload is selected by default; its rows (the stub's customers.csv) load.
    _shows(page, "customers.csv")
    scan(page, "streamlit_review")


def test_streamlit_import_history_with_entries(streamlit_page, scan):
    page = streamlit_page()
    page.get_by_role("link", name="Import history").click()
    _shows(page, "Every upload in this tenant")
    _shows(page, "newest first")  # the list itself has loaded
    scan(page, "streamlit_import_history")


def test_streamlit_imported_files(streamlit_page, scan):
    page = streamlit_page()
    page.get_by_role("link", name="Imported files").click()
    _shows(page, "customers.csv")  # stub_api.FILES
    scan(page, "streamlit_imported_files")


def test_streamlit_upload_with_a_file_chosen(streamlit_page, scan):
    """The state the React mapping dialog scan covered: a file chosen, its preview and the rename and type widgets."""
    page = streamlit_page()
    page.get_by_role("link", name="Upload").click()
    page.get_by_role("heading", name="Upload").first.wait_for(state="visible", timeout=TIMEOUT_MS)
    page.locator("input[type=file]").set_input_files(files=[CSV])
    _shows(page, "2 columns")
    scan(page, "streamlit_upload_file_chosen")


def test_streamlit_server_audit_events(streamlit_page, scan):
    """The second view of the history page, the one the React audit log scans covered."""
    page = streamlit_page()
    page.get_by_role("link", name="Import history").click()
    page.get_by_text("Server audit events", exact=True).click()
    _shows(page, "2 events")
    scan(page, "streamlit_audit_events")


def test_streamlit_change_password(streamlit_page, scan):
    page = streamlit_page()
    page.get_by_role("link", name="Change password").click()
    page.get_by_role("heading", name="Change password").first.wait_for(state="visible", timeout=TIMEOUT_MS)
    scan(page, "streamlit_change_password")
