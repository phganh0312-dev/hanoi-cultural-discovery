from collections import OrderedDict, deque
from math import ceil
from threading import Lock
from time import monotonic

from fastapi import HTTPException, Request


class InMemoryRateLimiter:
    """Small process-local sliding-window limiter for low-volume auth routes."""

    def __init__(self, max_clients: int = 4096) -> None:
        self._max_clients = max_clients
        self._requests: OrderedDict[tuple[str, str], deque[float]] = OrderedDict()
        self._lock = Lock()

    def check(self, request: Request, bucket: str, limit: int, window_seconds: int) -> None:
        client_host = request.client.host if request.client is not None else "unknown"
        key = (bucket, client_host)
        now = monotonic()
        cutoff = now - window_seconds

        with self._lock:
            timestamps = self._requests.get(key)
            if timestamps is None:
                if len(self._requests) >= self._max_clients:
                    self._requests.popitem(last=False)
                timestamps = deque()
                self._requests[key] = timestamps
            self._requests.move_to_end(key)

            while timestamps and timestamps[0] <= cutoff:
                timestamps.popleft()

            if len(timestamps) >= limit:
                retry_after = max(1, ceil(window_seconds - (now - timestamps[0])))
                raise HTTPException(
                    status_code=429,
                    detail="Quá nhiều yêu cầu. Vui lòng thử lại sau.",
                    headers={"Retry-After": str(retry_after)},
                )

            timestamps.append(now)
