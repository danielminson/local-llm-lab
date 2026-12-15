import pytest
from durations import parse_duration
from retry import backoff_delays
from scheduler import Scheduler, Task, CycleError, UnknownDependencyError
from timeline import critical_path


def make(*tasks):
    s = Scheduler()
    for t in tasks:
        s.add(t)
    return s


def test_h_duration_edges():
    assert parse_duration(" 1h 1m 1s ") == 3661
    assert parse_duration("0") == 0
    for bad in ["1h-30m", "h", "1 h", "1.5h"]:
        with pytest.raises(ValueError):
            parse_duration(bad)


def test_h_retry_float():
    assert backoff_delays(0.5, 1, 0.5, 3) == [0.5, 0.5, 0.5]


def test_h_self_cycle():
    s = make(Task("a", deps=["a"]))
    with pytest.raises(CycleError) as e:
        s.order()
    assert e.value.cycle == ["a", "a"]


def test_h_cycle_not_at_start():
    s = make(Task("a"), Task("z", deps=["y"]), Task("y", deps=["x"]), Task("x", deps=["z"]))
    with pytest.raises(CycleError) as e:
        s.order()
    assert e.value.cycle == ["x", "z", "y", "x"]


def test_h_diamond_priority():
    s = make(Task("d", deps=["b", "c"]), Task("b", priority=1, deps=["a"]), Task("c", priority=9, deps=["a"]), Task("a"))
    assert s.order() == ["a", "c", "b", "d"]


def test_h_priority_released_late():
    s = make(Task("a"), Task("m", priority=1), Task("z", priority=100, deps=["a"]))
    assert s.order() == ["m", "a", "z"]


def test_h_unknown_dep_beats_order():
    s = make(Task("b", deps=["nope"]), Task("a"))
    with pytest.raises(UnknownDependencyError):
        s.order()


def test_h_critical_path_diamond():
    s = make(Task("a", 1), Task("b", 5, deps=["a"]), Task("c", 2, deps=["a"]), Task("d", 1, deps=["b", "c"]))
    assert critical_path(s) == (7, ["a", "b", "d"])


def test_h_critical_path_tie_lex():
    s = make(Task("a", 1), Task("x", 2, deps=["a"]), Task("b", 1), Task("c", 2, deps=["b"]))
    assert critical_path(s) == (3, ["a", "x"])


def test_h_critical_path_cycle():
    s = make(Task("a", 1, deps=["b"]), Task("b", 1, deps=["a"]))
    with pytest.raises(CycleError):
        critical_path(s)
