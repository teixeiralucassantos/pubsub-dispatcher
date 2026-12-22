"""MQTT-style topic matching: dot-separated segments, `+` matches
exactly one segment, and `#` matches zero or more trailing segments
(valid only as the pattern's last segment).
"""

from __future__ import annotations

__all__ = ["TopicError", "matches"]


class TopicError(ValueError):
    pass


def _validate_pattern(segments: list[str]) -> None:
    for i, segment in enumerate(segments):
        if segment == "#" and i != len(segments) - 1:
            raise TopicError("'#' is only valid as the last segment of a pattern")
        if not segment and segment != "#":
            raise TopicError("topic segments must not be empty")


def matches(pattern: str, topic: str) -> bool:
    pattern_segments = pattern.split(".")
    topic_segments = topic.split(".")
    _validate_pattern(pattern_segments)

    i = 0
    for segment in pattern_segments:
        if segment == "#":
            # '#' matches everything remaining, including zero
            # further segments - "orders.#" matches "orders" itself,
            # not just "orders.created" and deeper.
            return True
        if i >= len(topic_segments):
            return False  # pattern has more required segments than the topic has
        if segment == "+":
            # '+' matches exactly one segment - it must consume one,
            # never zero and never more than one. This is the key
            # distinction from '#': "orders.+" does NOT match the
            # bare topic "orders" the way "orders.#" would.
            i += 1
            continue
        if segment != topic_segments[i]:
            return False
        i += 1

    # Every pattern segment was consumed - the topic must also be
    # fully consumed (same length), or "orders" would wrongly match
    # the pattern "orders.created" just because its prefix matches.
    return i == len(topic_segments)
