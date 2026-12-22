import pytest

from pubsub_dispatcher.matching import TopicError, matches


class TestExactMatching:
    def test_identical_topics_match(self):
        assert matches("orders.created", "orders.created")

    def test_different_topics_do_not_match(self):
        assert not matches("orders.created", "orders.deleted")

    def test_a_prefix_alone_does_not_match_a_longer_topic(self):
        assert not matches("orders", "orders.created")

    def test_a_longer_pattern_does_not_match_a_shorter_topic(self):
        assert not matches("orders.created", "orders")


class TestSingleLevelWildcard:
    def test_plus_matches_exactly_one_segment(self):
        assert matches("orders.+", "orders.created")

    def test_plus_does_not_match_zero_segments(self):
        """The key distinction from '#': '+' requires exactly one
        segment to be present, never zero."""
        assert not matches("orders.+", "orders")

    def test_plus_does_not_match_two_segments(self):
        assert not matches("orders.+", "orders.created.extra")

    def test_plus_in_the_middle_of_a_pattern(self):
        assert matches("orders.+.created", "orders.123.created")
        assert not matches("orders.+.created", "orders.123.deleted")

    def test_multiple_plus_wildcards(self):
        assert matches("a.+.+.d", "a.b.c.d")
        assert not matches("a.+.+.d", "a.b.c.e")


class TestMultiLevelWildcard:
    def test_hash_matches_everything_after_its_position(self):
        assert matches("orders.#", "orders.created")
        assert matches("orders.#", "orders.created.extra.more")

    def test_hash_matches_zero_trailing_segments_too(self):
        """'orders.#' must also match the bare topic 'orders' itself
        - '#' matches ZERO or more remaining segments, not one or
        more."""
        assert matches("orders.#", "orders")

    def test_bare_hash_matches_everything(self):
        assert matches("#", "anything.at.all")
        assert matches("#", "x")

    def test_hash_not_at_the_end_raises(self):
        with pytest.raises(TopicError, match="last segment"):
            matches("orders.#.extra", "orders.x.extra")


class TestInvalidPatterns:
    def test_empty_segment_raises(self):
        with pytest.raises(TopicError):
            matches("orders..created", "orders.x.created")
