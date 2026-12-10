"""Semicolon, tab and pipe files parse into columns, and comma files parse exactly as before.

The delimiter is read from the header line (api.services.csv_parse.detect_delimiter). Every loader and the preview
parse through parse_csv, so these cover them all. No database, no network.
"""

from __future__ import annotations

import pytest

from api.services.csv_parse import build_preview, detect_delimiter, parse_csv

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("a,b\n1,2\n", ","),
        ("a;b\n1;2\n", ";"),
        ("a\tb\n1\t2\n", "\t"),
        ("a|b\n1|2\n", "|"),
        ("only\n1\n", ","),
        ("", ","),
        ("﻿a;b\n1;2\n", ";"),
    ],
)
def test_detect_delimiter(text, expected):
    assert detect_delimiter(text) == expected


def test_comma_in_header_wins_over_other_candidates():
    # A comma file whose values hold semicolons and pipes stays a comma file.
    assert detect_delimiter("name,notes\nx,a;b;c|d\n") == ","


def test_delimiters_inside_quoted_header_cells_do_not_count():
    assert detect_delimiter('"a,b";c\n1;2\n') == ";"
    assert parse_csv('"a,b";c\n1;2\n') == [["a,b", "c"], ["1", "2"]]


def test_only_the_header_line_decides():
    # Later lines are never consulted, so a stray comma in the data cannot switch the delimiter.
    assert parse_csv("a;b\n1,5;2\n") == [["a", "b"], ["1,5", "2"]]


@pytest.mark.parametrize("sep", [";", "\t", "|"])
def test_parse_splits_on_detected_delimiter(sep):
    text = f'id{sep}name{sep}note\n1{sep}Ann{sep}"has {sep} inside"\n2{sep}Bob{sep}\n'
    assert parse_csv(text) == [["id", "name", "note"], ["1", "Ann", f"has {sep} inside"], ["2", "Bob", ""]]


def test_comma_files_unchanged():
    text = 'id,name\n1,"Smith, J"\n2,"line\nbreak"\n'
    assert parse_csv(text) == [["id", "name"], ["1", "Smith, J"], ["2", "line\nbreak"]]


def test_preview_of_semicolon_file_has_columns():
    preview = build_preview("id;amount;when\n1;2.5;2026-01-01\n2;3.5;2026-01-02\n")
    assert preview["headers"] == ["id", "amount", "when"]
    assert preview["inferredTypes"] == ["int8", "numeric", "date"]
