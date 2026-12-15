def backoff_delays(base, factor, max_delay, attempts):
    if base <= 0 or factor < 1 or max_delay < base or attempts < 0:
        raise ValueError("invalid backoff parameters")
    return [min(base * factor ** i, max_delay) for i in range(attempts)]
