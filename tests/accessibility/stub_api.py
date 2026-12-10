"""The API as the Streamlit app sees it during an accessibility scan (#168).

The scans check the *front end's* markup, so they need no database and no API process: every ``/api/**`` request is
answered here with a fixed response (served over HTTP by conftest.stub_api_url). Same inputs, same pages, same result
on every run, and a backend-only pull request cannot change what is scanned.

A payload the app cannot read shows up as a page with an error instead of the content, which the scenarios' content
checks catch.

No Playwright import here: this module only describes data.
"""

from __future__ import annotations

from typing import Any

SESSION = {
    "token": "a11y-scan-token",
    "expiresAt": "2099-01-01T00:00:00Z",
    "username": "ada",
    "tenant": "acme",
    "role": "admin",
}

FILES = [
    {
        "id": "1",
        "file_name": "customers.csv",
        "table_name": "csv_customers",
        "row_count": 120,
        "total_rows": 125,
        "failed_rows": 5,
        "uploader": "ada",
        "upload_id": "101",
        "column_names": ["id", "name", "email"],
        "created_at": "2026-11-01T01:02:03Z",
    }
]

# What the Streamlit app signs in with (its roles are the API's: tenant_admin, not the React app's "admin").
STREAMLIT_SESSION = {**SESSION, "role": "tenant_admin"}
STREAMLIT_PASSWORD = "a11y-password"

# One upload's detail (GET /api/csv/uploads/{id}): the row errors the history screen lists.
UPLOAD_DETAIL = {"rowErrors": [{"rowNumber": 1, "column": "date", "value": "27 Oct 26", "reason": "not a timestamp"}]}

TE_TABLES = [
    {"table": "organisations", "exists": True, "rowCount": 3},
    {"table": "programs", "exists": True, "rowCount": 2},
]

# Import history, kept by the browser (localStorage), one job per kind of outcome.
_LOG = [{"step": "done", "level": "info", "message": "Imported 120 rows"}]
JOBS = [
    {
        "id": "j1",
        "batchId": "b1",
        "name": "customers.csv",
        "size": 2048,
        "status": "done",
        "progress": 100,
        "createdAt": 1793500000000,
        "insertedRows": 120,
        "totalRows": 125,
        "failedRows": 5,
        "tableName": "csv_customers",
        "columns": ["id", "name", "email"],
        "types": ["int8", "text", "text"],
        "logs": _LOG,
    },
    {
        "id": "j2",
        "batchId": "b1",
        "name": "orders.csv",
        "size": 100,
        "status": "error",
        "progress": 100,
        "createdAt": 1793500100000,
        "errorMessage": "None of the 2 rows could be imported",
        "rowErrors": [{"row": 1, "column": "date", "value": "27 Oct 26", "reason": "not a timestamp"}],
    },
    {
        "id": "j3",
        "batchId": "b1",
        "name": "dup.csv",
        "size": 100,
        "status": "duplicate",
        "progress": 100,
        "createdAt": 1793500200000,
        "existingFileName": "customers.csv",
        "duplicateReason": "content",
        "tableName": "csv_customers",
    },
]

# Every upload attempt, failed ones included (the "Upload attempts" card on the upload page).
UPLOADS = [
    {
        "id": "101",
        "file_name": "orders.csv",
        "mode": "dynamic",
        "status": "failed",
        "total_rows": 2,
        "imported_rows": 0,
        "failed_rows": 2,
        "uploader": "ada",
        "uploaded_at": "2026-11-02T03:04:05Z",
    },
    {
        "id": "102",
        "file_name": "customers.csv",
        "mode": "dynamic",
        "status": "partly_imported",
        "total_rows": 125,
        "imported_rows": 120,
        "failed_rows": 5,
        "uploader": "ada",
        "uploaded_at": "2026-11-01T01:02:03Z",
    },
    {
        "id": "103",
        "file_name": "empty.csv",
        "mode": "dynamic",
        "status": "rejected",
        "total_rows": None,
        "imported_rows": None,
        "failed_rows": None,
        "uploader": "ada",
        "uploaded_at": "2026-11-01T00:00:00Z",
    },
]

REVIEW_PAGE = {
    "fileName": "customers.csv",
    "columns": ["id", "name"],
    "types": ["int8", "text"],
    "total": 2,
    "offset": 0,
    "limit": 50,
    "excludedRows": 0,
    "editedRows": 0,
    "rows": [
        {
            "rowNumber": 1,
            "original": ["1", "Ada"],
            "current": ["1", "Ada"],
            "editedColumns": [],
            "decision": "include",
            "decisionReason": None,
            "errors": [],
        },
        {
            "rowNumber": 2,
            "original": ["x", "Bob"],
            "current": ["x", "Bob"],
            "editedColumns": [],
            "decision": "include",
            "decisionReason": None,
            "errors": [{"column": "id", "value": "x", "reason": '"x" is not a whole number'}],
        },
    ],
}

PREVIEW = {
    "status": "ok",
    "headers": ["id", "name"],
    "columns": ["id", "name"],
    "inferredTypes": ["int8", "text"],
    "sampleRows": [["1", "a"], ["2", "b"]],
    "totalRowsApprox": 2,
    "teTableMatch": None,
}

# route -> JSON body. A callable receives the request path and returns the body.
Responses = dict[str, Any]


# The server's audit events, for the Streamlit history page's second view (GET /api/audit/events). Fake names only.
AUDIT_EVENTS = {
    "classification": "OFFICIAL",
    "total": 2,
    "limit": 100,
    "offset": 0,
    "entries": [
        {
            "id": "1",
            "performedAt": "2026-11-02T09:30:00+00:00",
            "actor": "ada",
            "action": "import",
            "fileId": None,
            "fileName": "orders.csv",
            "tableName": "orders",
            "mode": "dynamic",
            "before": None,
            "after": None,
        },
        {
            "id": "2",
            "performedAt": "2026-11-02T09:10:00+00:00",
            "actor": "rita",
            "action": "upload",
            "fileId": None,
            "fileName": "orders.csv",
            "tableName": "orders",
            "mode": "dynamic",
            "before": None,
            "after": None,
        },
    ],
}


def default_responses() -> Responses:
    return {
        "/api/csv/files": FILES,
        "/api/csv/uploads": [],
        "/api/te/tables": TE_TABLES,
        "/api/csv/preview": PREVIEW,
        "/api/auth/login": {"detail": "Invalid credentials"},
    }


def respond(path: str, responses: Responses) -> tuple[int, Any]:
    """(status, body) for one request path."""
    if path in responses:
        body = responses[path]
        body = body(path) if callable(body) else body
        # A login that is meant to fail is the only 401 in the app that stays on the page.
        return (401, body) if path == "/api/auth/login" and not _is_session(body) else (200, body)
    if path.startswith("/api/csv/uploads/") and path.endswith("/rows"):
        return 200, REVIEW_PAGE
    if path.startswith("/api/csv/uploads/") and path.count("/") == 4:
        return 200, UPLOAD_DETAIL
    return 404, {"detail": f"a11y stub has no response for {path}"}


def _is_session(body: Any) -> bool:
    return isinstance(body, dict) and "token" in body
