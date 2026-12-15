def backoff_delays(base, factor, max_delay, attempts):
    delays = []
    for i in range(attempts):
        delays.append(max(base * factor ** i, max_delay))
    return delays
