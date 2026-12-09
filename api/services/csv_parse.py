"""CSV parsing, header sanitisation, type inference and value casting.

Python port of the frontend's csv.functions.ts / csv-preview.ts logic so that
server behaviour matches what the UI previews. Kept dependency-free (no pandas)
— the files are parsed with the same quoted-field state machine as the TS code.
"""

from __future__ import annotations

import csv
import io
import re
from collections.abc import Callable
from datetime import datetime, timezone
from typing import Any, Optional

ALLOWED_TYPES = ["int8", "numeric", "date", "timestamptz", "boolean", "text"]

# BUG-028: map information_schema.columns.data_type values to one of the six
# ALLOWED_TYPES so te_loader can validate T&E-table cells client-side before
# INSERT. Returns None for column types we can't safely validate here (uuid,
# array, jsonb, user-defined enums, etc.) — the caller falls through to
# per-row server-side casting with a SAVEPOINT for those.
_PG_TYPE_MAP = {
    "bigint": "int8",
    "integer": "int8",
    "smallint": "int8",
    "int8": "int8",
    "int4": "int8",
    "int2": "int8",
    "numeric": "numeric",
    "decimal": "numeric",
    "real": "numeric",
    "double precision": "numeric",
    "float4": "numeric",
    "float8": "numeric",
    "date": "date",
    "timestamp with time zone": "timestamptz",
    "timestamp without time zone": "timestamptz",
    "timestamptz": "timestamptz",
    "timestamp": "timestamptz",
    "boolean": "boolean",
    "bool": "boolean",
    "text": "text",
    "character varying": "text",
    "varchar": "text",
    "character": "text",
    "char": "text",
    "citext": "text",
}


def pg_type_to_allowed_type(pg_data_type: str) -> Optional[str]:
    """Return the ALLOWED_TYPES entry that mirrors a Postgres data_type, or None.

    None signals "we can't validate this client-side" — the caller should let
    Postgres do the cast and report per-row failures via SAVEPOINT/ROLLBACK.
    Examples that return None: ``uuid``, ``ARRAY``, ``USER-DEFINED`` (enums),
    ``jsonb``, ``bytea``.
    """
    return _PG_TYPE_MAP.get((pg_data_type or "").strip().lower())


_RESERVED = {"_id", "_row_hash", "_created_at"}

_INT_RE = re.compile(r"^-?\d+$")
_NUM_RE = re.compile(r"^-?\d+(\.\d+)?$")
# A zero followed by another digit ("02134", "0412345678", "-007"): padding, not a number. A single zero ("0") and a zero
# before a decimal point ("0.5") do not match.
_PADDED_RE = re.compile(r"^-?0\d")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
INT8_MIN = -(2**63)  # PostgreSQL bigint bounds (#473)
INT8_MAX = 2**63 - 1
_BOOL_TRUE = {"true", "t", "yes", "y", "1"}
_BOOL_FALSE = {"false", "f", "no", "n", "0"}
_IDENT_RE = re.compile(r"^[a-z_][a-z0-9_]{0,62}$")


_DELIMITERS = ",;\t|"


def detect_delimiter(text: str) -> str:
    """Pick the delimiter from the header line: comma if it has one, else the most frequent of ``; tab |``.

    Only characters outside double quotes count. A header with no candidate at all (one column) is read as comma.
    Decided from the header alone, so a file whose header has a comma parses exactly as before.
    """
    counts = dict.fromkeys(_DELIMITERS, 0)
    in_quotes = False
    for ch in text[1:] if text.startswith("﻿") else text:
        if ch == '"':
            in_quotes = not in_quotes
        elif in_quotes:
            continue
        elif ch in "\r\n":
            break
        elif ch in counts:
            counts[ch] += 1
    if counts[","]:
        return ","
    best = max(_DELIMITERS[1:], key=lambda d: counts[d])
    return best if counts[best] else ","


class MalformedCsv(ValueError):
    """A quoted field that is never closed (#472). ``line`` is where its opening quote is."""

    def __init__(self, line: int) -> None:
        super().__init__(f'A quoted field starting on line {line} is never closed. Add the closing " and upload again.')
        self.line = line


def parse_csv(text: str, max_rows: int | None = None) -> list[list[str]]:
    """Parse CSV handling quoted fields, escaped quotes and embedded newlines.

    The delimiter comes from :func:`detect_delimiter` (comma, semicolon, tab or pipe).
    ``max_rows`` stops after that many rows (the preview needs only the first ones).
    Raises :class:`MalformedCsv` when a quoted field is still open at the end of the input (#472):
    before, the rest of the file was silently merged into one cell.
    """
    rows: list[list[str]] = []
    field = ""
    row: list[str] = []
    in_quotes = False
    line = 1
    quote_line = 1
    src = text[1:] if text.startswith("﻿") else text
    delimiter = detect_delimiter(src)
    i = 0
    n = len(src)
    while i < n:
        ch = src[i]
        if in_quotes:
            if ch == '"':
                if i + 1 < n and src[i + 1] == '"':
                    field += '"'
                    i += 2
                    continue
                in_quotes = False
                i += 1
                continue
            if ch == "\n":
                line += 1
            field += ch
            i += 1
            continue
        if ch == '"':
            in_quotes = True
            quote_line = line
            i += 1
            continue
        if ch == delimiter:
            row.append(field)
            field = ""
            i += 1
            continue
        if ch == "\r":
            i += 1
            continue
        if ch == "\n":
            line += 1
            row.append(field)
            rows.append(row)
            if max_rows is not None and len(rows) >= max_rows:
                return rows
            row = []
            field = ""
            i += 1
            continue
        field += ch
        i += 1
    if in_quotes:
        raise MalformedCsv(quote_line)
    if field or row:
        row.append(field)
        rows.append(row)
    while rows and all(c == "" for c in rows[-1]):
        rows.pop()
    return rows


def sanitize_columns(headers: list[str]) -> list[str]:
    """Lowercase, strip invalid chars, dedupe — mirrors sanitizeColumns() in TS.

    BUG-036: keep bumping the numeric suffix until the candidate name isn't
    already assigned. The previous implementation incremented a per-stem
    counter without checking against previously assigned names, so unique
    input like ``["foo", "foo", "foo_2"]`` collapsed to
    ``["foo", "foo_2", "foo_2"]`` and the caller rejected the whole upload
    as "Duplicate sanitized column".
    """
    assigned: set[str] = set()
    counter: dict[str, int] = {}
    out: list[str] = []
    for idx, h in enumerate(headers):
        base = _base_column_name(h, idx)
        name = base
        while name in assigned:
            counter[base] = counter.get(base, 0) + 1
            name = f"{base}_{counter[base] + 1}"
        assigned.add(name)
        out.append(name)
    return out


def _base_column_name(header: str, idx: int) -> str:
    """One header's safe identifier, before de-duplication against its siblings."""
    base = (header or f"column_{idx + 1}").lower().strip()
    base = re.sub(r"[^a-z0-9_]+", "_", base)
    # Check reserved names (all of which have a leading underscore, e.g.
    # "_id") before stripping underscores — otherwise "_id" strips to
    # "id" first and never matches _RESERVED, silently losing the
    # collision guard against the real system columns.
    if base in _RESERVED:
        base = f"{base}_col"
    base = base.strip("_")
    if not base:
        base = f"column_{idx + 1}"
    if base[0].isdigit():
        base = f"col_{base}"
    if len(base) > 55:
        base = base[:55]
    return base


def apply_header_mapping(headers: list[str], mapping: list[dict[str, Any]] | None) -> tuple[list[str], str | None]:
    """Apply user-confirmed header renames (#186) to the raw header row.

    ``mapping`` is a list of ``{"original": ..., "renamed": ...}``. A blank
    ``renamed`` keeps the original. Returns ``(headers, error)``; on error the
    headers are returned unchanged and nothing should be loaded. A rename is
    refused, rather than silently bent into ``name_2``, when it would collide
    with another column — the user asked for that exact name.
    """
    if not mapping:
        return headers, None

    renames: dict[str, str] = {}
    for entry in mapping:
        original = entry["original"]
        if original in renames:
            return headers, f'Header mapping lists "{original}" more than once.'
        if original not in headers:
            return headers, f'Header mapping refers to "{original}", which is not a header in this file.'
        renames[original] = (entry.get("renamed") or "").strip()

    mapped = [renames.get(h) or h for h in headers]
    renamed_idx = {i for i, h in enumerate(headers) if renames.get(h)}
    by_base: dict[str, list[int]] = {}
    for i, h in enumerate(mapped):
        by_base.setdefault(_base_column_name(h, i), []).append(i)
    for base, idxs in by_base.items():
        if len(idxs) > 1 and renamed_idx.intersection(idxs):
            clash = next(i for i in idxs if i in renamed_idx)
            return headers, (
                f'Renaming a column to "{mapped[clash]}" would give two columns the '
                f'name "{base}". Choose a different name.'
            )
    return mapped, None


def extra_cells(raw: list[str], width: int) -> list[str]:
    """Non-empty cells beyond the header width (#82).

    A row wider than its header would otherwise lose those values silently.
    Empty trailing cells (a trailing comma, common in spreadsheet exports)
    carry no data and are ignored.
    """
    return [c for c in raw[width:] if c.strip()]


def ragged_row_reason(raw: list[str], width: int) -> str:
    return (
        f"Row has {len(raw)} cells but the header has {width}; "
        f"the extra value(s) would be lost, so the row was not imported."
    )


def valid_identifier(name: str) -> bool:
    return bool(_IDENT_RE.match(name))


def infer_type(values: list[str]) -> str:
    """Pick the narrowest type that fits all non-empty sampled values."""
    non_empty = [v.strip() for v in values if v is not None and v.strip() != ""]
    if not non_empty:
        return "text"

    def all_match(pred: Callable[[str], bool]) -> bool:
        return all(pred(v) for v in non_empty)

    # #352: identifiers such as postcodes, phone and account numbers keep their leading zeros only as text. Stored as a
    # number, 02134 becomes 2134 and the zeros cannot be recovered.
    if all_match(lambda v: bool(_NUM_RE.match(v))) and any(_PADDED_RE.match(v) for v in non_empty):
        return "text"
    if all_match(lambda v: bool(_INT_RE.match(v))):
        return "int8"
    if all_match(lambda v: bool(_NUM_RE.match(v))):
        return "numeric"
    if all_match(lambda v: v.lower() in _BOOL_TRUE or v.lower() in _BOOL_FALSE):
        return "boolean"
    if all_match(lambda v: bool(_DATE_RE.match(v)) and _valid_date(v)):
        return "date"
    if all_match(_valid_timestamp):
        return "timestamptz"
    return "text"


def _valid_date(v: str) -> bool:
    try:
        datetime.strptime(v, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def _valid_timestamp(v: str) -> bool:
    try:
        datetime.fromisoformat(v.replace("Z", "+00:00"))
        return True
    except ValueError:
        return False


def cast_value(raw: str, col_type: str) -> tuple[bool, Optional[object], Optional[str]]:
    """Returns (ok, value, error_reason). Mirrors castValue() in TS."""
    v = (raw or "").strip()
    if v == "":
        return True, None, None
    if col_type == "int8":
        if not _INT_RE.match(v):
            return False, None, f'"{raw}" is not a whole number'
        n = int(v)
        # #473: the syntax check passes values PostgreSQL bigint cannot store, which then fail the whole batch.
        if not INT8_MIN <= n <= INT8_MAX:
            return (
                False,
                None,
                f'"{raw}" is outside the range of a whole number PostgreSQL can store (-9223372036854775808 to 9223372036854775807)',
            )
        return True, n, None
    if col_type == "numeric":
        if not _NUM_RE.match(v):
            return False, None, f'"{raw}" is not a number'
        return True, v, None
    if col_type == "boolean":
        low = v.lower()
        if low in _BOOL_TRUE:
            return True, True, None
        if low in _BOOL_FALSE:
            return True, False, None
        return False, None, f'"{raw}" is not true/false'
    if col_type == "date":
        if not _DATE_RE.match(v) or not _valid_date(v):
            return False, None, f'"{raw}" is not a YYYY-MM-DD date'
        return True, v, None
    if col_type == "timestamptz":
        try:
            d = datetime.fromisoformat(v.replace("Z", "+00:00"))
        except ValueError:
            return False, None, f'"{raw}" is not a valid timestamp'
        if d.tzinfo is None:
            d = d.replace(tzinfo=timezone.utc)
        return True, d.isoformat(), None
    return True, raw, None


_FAST_PREVIEW_CHARS = 200_000  # below this a whole parse is cheap, so small files keep the exact old behaviour


def _preview_rows(text: str, head: int) -> tuple[list[list[str]], int]:
    """The first ``head`` rows (or all of a short file) and how many data rows the file has (M7, #111).

    Parsing 100,000 rows in Python took 1.4 s, most of the first preview page. A large file is parsed only as far
    as the head, and its rows are counted with the C csv reader: the count is the "approx" in totalRowsApprox, and
    differs from a full parse only by trailing blank rows. If the head ends in blank lines the whole file is
    parsed, as before, because a full parse drops trailing blank rows and that could change the head.
    """
    if len(text) > _FAST_PREVIEW_CHARS:
        rows = parse_csv(text, max_rows=head)
        if len(rows) >= head and any(cell != "" for cell in rows[-1]):
            counted = sum(1 for row in csv.reader(io.StringIO(text, newline="")) if row)
            return rows, max(counted - 1, 0)
    rows = parse_csv(text)
    return rows, max(len(rows) - 1, 0)


def build_preview(text: str, sample_rows: int = 10, infer_rows: int = 200) -> dict[str, Any]:
    """Preview payload: headers, sanitised columns, inferred types, sample rows."""
    try:
        rows, total_rows = _preview_rows(text, infer_rows + 1)
    except MalformedCsv as exc:
        return {"status": "invalid_structure", "reason": "malformed_csv", "message": str(exc)}
    if not rows:
        return {"status": "invalid_structure", "reason": "empty"}
    if len(rows) == 1:
        return {"status": "invalid_structure", "reason": "header_only"}
    if all((c or "").strip() == "" for c in rows[0]):
        return {"status": "invalid_structure", "reason": "no_columns"}

    headers = rows[0]
    columns = sanitize_columns(headers)
    data = rows[1:]
    ncols = len(columns)

    inferred = []
    for c in range(ncols):
        sample = [r[c] if c < len(r) else "" for r in data[:infer_rows]]
        inferred.append(infer_type(sample))

    return {
        "status": "ok",
        "headers": headers,
        "columns": columns,
        "inferredTypes": inferred,
        "sampleRows": [r[:ncols] + [""] * (ncols - len(r)) for r in data[:sample_rows]],
        "totalRowsApprox": total_rows,
    }
