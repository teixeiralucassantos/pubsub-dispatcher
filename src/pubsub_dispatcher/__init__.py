"""A publish/subscribe event dispatcher with MQTT-style topic wildcards."""

from .dispatcher import Dispatcher
from .matching import TopicError, matches

__version__ = "0.1.0"

__all__ = ["Dispatcher", "TopicError", "matches"]
