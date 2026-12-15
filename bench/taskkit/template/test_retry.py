import pytest
from retry import backoff_delays


def test_growth_and_cap():
    assert backoff_delays(1, 2, 5, 5) == [1, 2, 4, 5, 5]


def test_zero_attempts():
    assert backoff_delays(1, 2, 5, 0) == []


@pytest.mark.parametrize("args", [(0, 2, 5, 3), (1, 0.5, 5, 3), (2, 2, 1, 3), (1, 2, 5, -1)])
def test_invalid(args):
    with pytest.raises(ValueError):
        backoff_delays(*args)
