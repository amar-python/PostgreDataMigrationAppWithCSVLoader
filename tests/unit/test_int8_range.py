"""#473: a whole number must be within PostgreSQL bigint range, or the row is refused with a row-level reason.

Before the fix, 9223372036854775808 passed the syntax check, then failed the whole dynamic load with
a generic database error and no row-level diagnosis.
"""

import pytest

from api.services.csv_parse import cast_value


@pytest.mark.parametrize("raw", ["0", "-1", "9223372036854775807", "-9223372036854775808"])
def test_values_inside_the_bigint_range_are_accepted(raw):
    ok, value, reason = cast_value(raw, "int8")
    assert ok and value == int(raw) and reason is None


@pytest.mark.parametrize("raw", ["9223372036854775808", "-9223372036854775809", "99999999999999999999999"])
def test_values_outside_the_bigint_range_are_refused_with_a_reason(raw):
    ok, value, reason = cast_value(raw, "int8")
    assert not ok and value is None
    assert "outside the range" in reason and raw in reason


def test_non_numbers_keep_their_existing_reason():
    ok, _, reason = cast_value("12a", "int8")
    assert not ok and reason == '"12a" is not a whole number'
