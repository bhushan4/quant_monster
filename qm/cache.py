"""A small in-memory cache that serves the last good answer when a source fails."""
import logging
import threading
import time
from datetime import datetime, timezone

log = logging.getLogger("qm")


class SourceError(Exception):
    """A data source could not answer. The message is shown to the user."""


class BadInput(ValueError):
    """The request itself is wrong, so retrying or using old data will not help."""


class Cache:
    def __init__(self, clock=time.monotonic, max_items=500):
        self._items, self._locks = {}, {}
        self._guard = threading.Lock()
        self._clock, self._max = clock, max_items

    def get(self, key, ttl, source, load):
        """Return {data, source, as_of, stale}. `source` is a label, or a function of the data."""
        with self._guard:
            lock = self._locks.setdefault(key, threading.Lock())
        with lock:  # one request per key at a time, so a burst makes a single upstream call
            hit = self._items.get(key)
            if hit and self._clock() - hit[0] < ttl:
                return hit[1]
            try:
                data = load()
            except BadInput:
                raise
            except Exception as e:
                log.warning("%s failed: %s", key, e)
                if hit:
                    return {**hit[1], "stale": True}
                if isinstance(e, SourceError):
                    raise
                raise SourceError(f"{type(e).__name__}: {str(e)[:200]}") from e
            answer = {
                "data": data,
                "source": source(data) if callable(source) else source,
                "as_of": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "stale": False,
            }
            with self._guard:
                self._items[key] = (self._clock(), answer)
                while len(self._items) > self._max:
                    self._items.pop(next(iter(self._items)))
            return answer
