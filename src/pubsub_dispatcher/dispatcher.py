"""A publish/subscribe event dispatcher: subscribers register against
a topic pattern (which may use `+`/`#` wildcards) and are called
whenever a published topic matches it.
"""

from __future__ import annotations

import itertools
from typing import Callable

from .matching import matches

__all__ = ["Dispatcher"]

Handler = Callable[[str, dict], None]


class Dispatcher:
    def __init__(self) -> None:
        self._subscriptions: dict[int, tuple[str, Handler]] = {}
        self._id_counter = itertools.count()
        self.errors: list[tuple[int, Exception]] = []

    def subscribe(self, pattern: str, handler: Handler) -> int:
        subscription_id = next(self._id_counter)
        self._subscriptions[subscription_id] = (pattern, handler)
        return subscription_id

    def unsubscribe(self, subscription_id: int) -> bool:
        return self._subscriptions.pop(subscription_id, None) is not None

    def publish(self, topic: str, payload: dict | None = None) -> int:
        payload = payload or {}
        delivered = 0
        for subscription_id, (pattern, handler) in list(self._subscriptions.items()):
            if not matches(pattern, topic):
                continue
            try:
                handler(topic, payload)
                delivered += 1
            except Exception as exc:
                # One subscriber's exception must never prevent the
                # rest from being notified - a single buggy or
                # failing handler should not silently take down every
                # other subscriber's delivery for this publish.
                # Errors are recorded rather than swallowed entirely,
                # so a caller can inspect what went wrong afterward.
                self.errors.append((subscription_id, exc))
        return delivered
