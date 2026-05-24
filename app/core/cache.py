from datetime import datetime, timedelta
from threading import Lock


class Cache:
    def __init__(self, ttl_minutes: int = 30):
        self.ttl = timedelta(minutes=ttl_minutes)
        self._data = None
        self._time = None
        self._lock = Lock()

    def is_valid(self) -> bool:
        with self._lock:
            if self._data is None or self._time is None:
                return False
            return datetime.now() - self._time < self.ttl

    def get(self):
        with self._lock:
            return self._data

    def set(self, data: dict):
        with self._lock:
            self._data = data
            self._time = datetime.now()

    def invalidate(self):
        with self._lock:
            self._data = None
            self._time = None