import pytest
from durations import parse_duration


def test_simple_units():
    assert parse_duration("45s") == 45
    assert parse_duration("2d") == 172800


def test_combined():
    assert parse_duration("1h30m") == 5400


def test_spaces_and_order():
    assert parse_duration("30m 1h") == 5400


def test_bare_number():
    assert parse_duration("90") == 90


@pytest.mark.parametrize("bad", ["", "abc", "1x", "5m foo"])
def test_invalid(bad):
    with pytest.raises(ValueError):
        parse_duration(bad)
