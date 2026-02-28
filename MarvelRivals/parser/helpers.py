# helpers.py

from datetime import datetime, timedelta

def parse_relative_time(text: str) -> datetime:
    """
    '8 hours ago', '5 minutes ago' → datetime
    """
    now = datetime.now()
    parts = text.strip().lower().split()
    if len(parts) >= 2 and parts[-1] == 'ago':
        try:
            n = int(parts[0]); u = parts[1]
        except ValueError:
            return now
        if 'hour' in u:   return now - timedelta(hours=n)
        if 'minute' in u: return now - timedelta(minutes=n)
        if 'day' in u:    return now - timedelta(days=n)
        if 'second' in u: return now - timedelta(seconds=n)
    return now

def parse_duration(text: str) -> int:
    """
    '6m 13s' → total seconds
    """
    secs = 0
    for token in text.split():
        if token.endswith('m'):
            secs += int(token[:-1]) * 60
        elif token.endswith('s'):
            secs += int(token[:-1])
    return secs
