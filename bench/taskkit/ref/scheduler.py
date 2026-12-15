import heapq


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
        if task.name in self.tasks:
            raise ValueError(f"duplicate task: {task.name}")
        self.tasks[task.name] = task

    def _validate(self):
        for name in sorted(self.tasks):
            for dep in self.tasks[name].deps:
                if dep not in self.tasks:
                    raise UnknownDependencyError(name, dep)
        state = {}
        stack = []

        def visit(name):
            state[name] = 1
            stack.append(name)
            for dep in self.tasks[name].deps:
                if state.get(dep) == 1:
                    cyc = stack[stack.index(dep):]
                    i = cyc.index(min(cyc))
                    cyc = cyc[i:] + cyc[:i]
                    raise CycleError(cyc + [cyc[0]])
                if dep not in state:
                    visit(dep)
            stack.pop()
            state[name] = 2

        for name in sorted(self.tasks):
            if name not in state:
                visit(name)

    def order(self):
        self._validate()
        waiting = {n: set(t.deps) for n, t in self.tasks.items()}
        dependents = {n: [] for n in self.tasks}
        for n, deps in waiting.items():
            for d in deps:
                dependents[d].append(n)
        heap = [(-self.tasks[n].priority, n) for n, deps in waiting.items() if not deps]
        heapq.heapify(heap)
        out = []
        while heap:
            _, n = heapq.heappop(heap)
            out.append(n)
            for m in dependents[n]:
                waiting[m].discard(n)
                if not waiting[m]:
                    heapq.heappush(heap, (-self.tasks[m].priority, m))
        return out
