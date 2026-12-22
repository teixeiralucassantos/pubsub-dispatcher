# pubsub-dispatcher

A publish/subscribe event dispatcher with MQTT-style topic
wildcards: `+` matches exactly one dot-separated segment, `#` matches
zero or more trailing segments, and a subscriber's own exception
never prevents other subscribers from being notified.

## Decisions worth meaningful

- **`#` matches zero or more trailing segments; `+` matches exactly
  one - never zero.** This is the key distinction between the two
  wildcards: `"orders.#"` matches the bare topic `"orders"` itself (no
  trailing segments at all), while `"orders.+"` does *not* - `+`
  specifically requires one segment to actually be present. Checked
  directly in both directions.
- **`#` is only valid as a pattern's last segment**, and this is
  validated and rejected outright (`"orders.#.extra"` raises) rather
  than silently matching something unintended - since `#` means
  "everything from here on," having anything declared after it in the
  pattern text is inherently contradictory.
- **A subscriber's exception during `publish()` never prevents other
  subscribers from running.** Each handler call is wrapped
  individually; a failure is recorded in `dispatcher.errors` (with
  which subscription raised it) rather than silently swallowed, but
  the dispatch loop continues to every other matching subscriber
  regardless. This is the single most important correctness property
  of an event dispatcher used across independent subscribers - one
  buggy or temporarily-failing handler (a downstream service outage,
  say) must never take the rest of the system down with it.
- **`publish()` returns the count of subscribers that were
  *successfully* delivered to**, excluding any that raised - a
  caller checking "did this reach anyone?" gets an answer that
  reflects what actually happened, not just how many subscriptions
  existed.

## Usage

```python
from pubsub_dispatcher import Dispatcher

d = Dispatcher()
d.subscribe("orders.created", lambda topic, payload: print("new order", payload["id"]))
d.subscribe("orders.#", lambda topic, payload: audit_log(topic, payload))

d.publish("orders.created", {"id": 42})
```

## Tests

`pytest` (28 tests) plus an end-to-end demo: a simulated order-
processing pipeline with specific, single-level-wildcard, and multi-
level-wildcard subscribers, one of which deliberately fails
(simulating a downstream outage), confirming the rest still run and
the failure is recorded, then a follow-up successful publish and a
deeply nested topic that should only reach the `#` subscriber.

- `test_plus_does_not_match_zero_segments` and
  `test_hash_matches_zero_trailing_segments_too` are the direct
  regression coverage for the `+`-vs-`#` zero-segment distinction.
- `test_a_failing_handler_does_not_prevent_other_handlers_from_running`
  is the direct regression coverage for subscriber isolation, the
  dispatcher's core correctness property.
- `test_hash_not_at_the_end_raises` covers the `#`-must-be-last
  validation.

## Known limitations

- No wildcard support on the *publishing* side - `publish()` always
  takes a concrete topic, never a pattern; only subscription patterns
  may contain `+`/`#`.
- Delivery is synchronous and in subscription-registration order;
  there's no async dispatch, retry, or at-least-once delivery
  guarantee beyond "the handler was called once during this
  `publish()`."
- `errors` accumulates indefinitely across every `publish()` call -
  there's no automatic clearing or size cap, so a caller tracking
  errors over a long-running process should manage that list itself.
