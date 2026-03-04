from collections import defaultdict, deque
from datetime import datetime, timedelta


class SlidingStats:
    def __init__(self, maxlen: int = 3600):
        self.values = defaultdict(lambda: deque(maxlen=maxlen))

    def push(self, key: str, value: float) -> None:
        self.values[key].append((datetime.utcnow(), value))

    def avg_since(self, key: str, seconds: int) -> float:
        now = datetime.utcnow()
        cutoff = now - timedelta(seconds=seconds)
        vals = [v for t, v in self.values[key] if t >= cutoff]
        return sum(vals) / len(vals) if vals else 0.0
