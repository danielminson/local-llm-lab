class CycleError(Exception):
    def __init__(self, cycle):
        super().__init__(" -> ".join(cycle))
        self.cycle = cycle


class UnknownDependencyError(Exception):
    def __init__(self, task, dep):
        super().__init__(f"{task} depends on unknown task {dep}")
        self.task = task
        self.dep = dep


class Task:
    def __init__(self, name, duration=0, priority=0, deps=()):
        self.name = name
        self.duration = duration
        self.priority = priority
        self.deps = list(deps)


class Scheduler:
    def __init__(self):
        self.tasks = {}

    def add(self, task):
        self.tasks[task.name] = task

    def order(self):
        seen = set()
        out = []

        def visit(name):
            if name in seen:
                return
            seen.add(name)
            for dep in self.tasks[name].deps:
                visit(dep)
            out.append(name)

        for name in sorted(self.tasks):
            visit(name)
        return out
