import re

UNITS = {"s": 1, "m": 60, "h": 3600, "d": 86400}
_PART = re.compile(r"(\d+)([smhd])")


def parse_duration(text):
    text = text.strip()
    if text.isdigit():
        return int(text)
    total = 0
    found = False
    pos = 0
    while pos < len(text):
        m = _PART.match(text, pos)
        if not m:
            raise ValueError(f"invalid duration: {text!r}")
        total += int(m.group(1)) * UNITS[m.group(2)]
        found = True
        pos = m.end()
        while pos < len(text) and text[pos] == " ":
            pos += 1
    if not found:
        raise ValueError(f"invalid duration: {text!r}")
    return total
