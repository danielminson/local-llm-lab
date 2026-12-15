import re

UNITS = {"s": 1, "m": 60, "h": 3600, "d": 86400}


def parse_duration(text):
    text = text.strip()
    if text.isdigit():
        return int(text)
    total = 0
    for num, unit in re.findall(r"(\d+)([smhd])", text):
        total += int(num) * UNITS[unit]
    return total
