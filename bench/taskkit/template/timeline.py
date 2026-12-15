def critical_path(scheduler):
    order = scheduler.order()
    total = sum(task.duration for task in scheduler.tasks.values())
    return total, order
