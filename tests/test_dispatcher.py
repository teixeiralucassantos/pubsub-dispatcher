from pubsub_dispatcher import Dispatcher


class TestSubscribeAndPublish:
    def test_matching_subscriber_receives_the_event(self):
        d = Dispatcher()
        received = []
        d.subscribe("orders.created", lambda t, p: received.append((t, p)))
        d.publish("orders.created", {"id": 1})
        assert received == [("orders.created", {"id": 1})]

    def test_non_matching_subscriber_does_not_receive_the_event(self):
        d = Dispatcher()
        received = []
        d.subscribe("orders.deleted", lambda t, p: received.append(t))
        d.publish("orders.created", {})
        assert received == []

    def test_publish_returns_the_number_of_subscribers_delivered_to(self):
        d = Dispatcher()
        d.subscribe("orders.created", lambda t, p: None)
        d.subscribe("orders.#", lambda t, p: None)
        count = d.publish("orders.created", {})
        assert count == 2

    def test_publish_with_no_subscribers_returns_zero(self):
        d = Dispatcher()
        assert d.publish("orders.created", {}) == 0

    def test_publish_with_no_payload_defaults_to_empty_dict(self):
        d = Dispatcher()
        received = []
        d.subscribe("orders.created", lambda t, p: received.append(p))
        d.publish("orders.created")
        assert received == [{}]


class TestWildcardSubscriptions:
    def test_multi_level_wildcard_subscriber_receives_nested_topics(self):
        d = Dispatcher()
        received = []
        d.subscribe("orders.#", lambda t, p: received.append(t))
        d.publish("orders.created.priority", {})
        assert received == ["orders.created.priority"]

    def test_multiple_subscribers_can_match_the_same_publish(self):
        d = Dispatcher()
        received = []
        d.subscribe("orders.created", lambda t, p: received.append("exact"))
        d.subscribe("orders.#", lambda t, p: received.append("wildcard"))
        d.subscribe("orders.+", lambda t, p: received.append("plus"))
        d.publish("orders.created", {})
        assert sorted(received) == ["exact", "plus", "wildcard"]


class TestUnsubscribe:
    def test_unsubscribe_stops_future_delivery(self):
        d = Dispatcher()
        received = []
        sub_id = d.subscribe("orders.created", lambda t, p: received.append(t))
        d.unsubscribe(sub_id)
        d.publish("orders.created", {})
        assert received == []

    def test_unsubscribe_returns_true_when_the_subscription_existed(self):
        d = Dispatcher()
        sub_id = d.subscribe("orders.created", lambda t, p: None)
        assert d.unsubscribe(sub_id) is True

    def test_unsubscribe_returns_false_for_an_unknown_id(self):
        d = Dispatcher()
        assert d.unsubscribe(9999) is False

    def test_unsubscribing_one_subscriber_does_not_affect_another(self):
        d = Dispatcher()
        received = []
        sub_id_a = d.subscribe("orders.created", lambda t, p: received.append("a"))
        d.subscribe("orders.created", lambda t, p: received.append("b"))
        d.unsubscribe(sub_id_a)
        d.publish("orders.created", {})
        assert received == ["b"]


class TestHandlerIsolation:
    def test_a_failing_handler_does_not_prevent_other_handlers_from_running(self):
        """The core correctness concern: one subscriber's exception
        must never take down delivery to every other subscriber for
        the same publish - a buggy handler should be isolated, not
        fatal to the whole dispatch."""
        d = Dispatcher()
        received = []

        def failing_handler(topic, payload):
            raise RuntimeError("boom")

        d.subscribe("orders.created", failing_handler)
        d.subscribe("orders.created", lambda t, p: received.append("second handler ran"))

        d.publish("orders.created", {})
        assert received == ["second handler ran"]

    def test_a_failing_handlers_exception_is_recorded(self):
        d = Dispatcher()

        def failing_handler(topic, payload):
            raise ValueError("specific failure")

        sub_id = d.subscribe("orders.created", failing_handler)
        d.publish("orders.created", {})
        assert len(d.errors) == 1
        recorded_id, exc = d.errors[0]
        assert recorded_id == sub_id
        assert isinstance(exc, ValueError)

    def test_publish_count_excludes_handlers_that_raised(self):
        d = Dispatcher()

        def failing_handler(topic, payload):
            raise RuntimeError("boom")

        d.subscribe("orders.created", failing_handler)
        d.subscribe("orders.created", lambda t, p: None)
        count = d.publish("orders.created", {})
        assert count == 1  # only the successful handler counts as "delivered"
