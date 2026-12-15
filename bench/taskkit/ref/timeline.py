def critical_path(scheduler):
    best = {}
    for name in scheduler.order():
        task = scheduler.tasks[name]
        pred = min(((-best[d][0], best[d][1]) for d in task.deps), default=(0, []))
        best[name] = (-pred[0] + task.duration, pred[1] + [name])
    if not best:
        return 0, []
    total, path = min(best.values(), key=lambda v: (-v[0], v[1]))
    return total, path
