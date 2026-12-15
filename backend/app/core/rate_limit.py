from collections import defaultdict, deque
from threading import Lock
from time import monotonic

from fastapi import HTTPException, Request

_events: dict[str, deque[float]] = defaultdict(deque)
_lock = Lock()


def check_rate(request: Request, scope: str, limit: int, window: int = 60) -> None:
    client = request.client.host if request.client else "unknown"
    key = f"{scope}:{client}"
    now = monotonic()
    with _lock:
        events = _events[key]
        while events and events[0] <= now - window:
            events.popleft()
        if len(events) >= limit:
            raise HTTPException(429, "Too many requests; try again later")
        events.append(now)
