import pytest
from scheduler import Scheduler, Task, CycleError, UnknownDependencyError


def make(*tasks):
    s = Scheduler()
    for t in tasks:
        s.add(t)
    return s


def test_deps_first():
    s = make(Task("b", deps=["a"]), Task("a"))
    assert s.order() == ["a", "b"]


def test_priority_then_name():
    s = make(Task("c", priority=1), Task("b", priority=5), Task("a", priority=1))
    assert s.order() == ["b", "a", "c"]


def test_duplicate():
    s = make(Task("a"))
    with pytest.raises(ValueError):
        s.add(Task("a"))


def test_unknown_dep():
    s = make(Task("a", deps=["zzz"]))
    with pytest.raises(UnknownDependencyError) as e:
        s.order()
    assert (e.value.task, e.value.dep) == ("a", "zzz")


def test_cycle():
    s = make(Task("a", deps=["c"]), Task("b", deps=["a"]), Task("c", deps=["b"]))
    with pytest.raises(CycleError) as e:
        s.order()
    assert e.value.cycle == ["a", "c", "b", "a"]
