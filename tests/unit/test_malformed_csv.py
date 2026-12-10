"""#472: a quoted field that is never closed is refused with its line, not silently merged into one cell.

Before the fix, the rest of the file after an unclosed quote became one cell and the file was accepted.
"""

import pytest

from api.services.csv_parse import MalformedCsv, build_preview, parse_csv


def test_an_unclosed_quote_is_refused_with_the_line_it_opens_on():
    with pytest.raises(MalformedCsv) as exc:
        parse_csv('name,org\nalpha,"gov\nbeta,prime\ngamma,AU\n')
    assert exc.value.line == 2
    assert "line 2" in str(exc.value)


def test_an_unclosed_quote_on_a_later_line_reports_that_line():
    with pytest.raises(MalformedCsv) as exc:
        parse_csv('a,b\n1,2\n3,"4\n5,6\n')
    assert exc.value.line == 3


def test_closed_quotes_and_escaped_quotes_still_parse():
    rows = parse_csv('name,note\nalpha,"multi\nline"\nbeta,"say ""hi"""\n')
    assert rows == [["name", "note"], ["alpha", "multi\nline"], ["beta", 'say "hi"']]


def test_the_preview_reports_a_structured_reason_instead_of_a_generic_failure():
    result = build_preview('name,org\nalpha,"gov\nbeta,prime\n')
    assert result["status"] == "invalid_structure"
    assert result["reason"] == "malformed_csv"
    assert "line 2" in result["message"]
