from scheduler import Scheduler, Task
from timeline import critical_path


def test_chain_beats_sum():
    s = Scheduler()
    for t in [Task("a", 2), Task("b", 3, deps=["a"]), Task("c", 10)]:
        s.add(t)
    assert critical_path(s) == (10, ["c"])


def test_empty():
    assert critical_path(Scheduler()) == (0, [])
