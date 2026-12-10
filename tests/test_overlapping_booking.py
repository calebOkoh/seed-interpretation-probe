"""Tests for the Week 1 overlapping-booking motivating example."""

import unittest
from datetime import datetime

from examples.overlapping_booking import (
    Booking,
    SEPARATING_INPUT,
    conflicts_closed,
    conflicts_half_open,
    demonstrate,
)


class TestOverlappingBooking(unittest.TestCase):
    def test_interpretations_agree_on_clear_overlap(self):
        a = Booking(datetime(2026, 1, 5, 9, 0), datetime(2026, 1, 5, 11, 0))
        b = Booking(datetime(2026, 1, 5, 10, 0), datetime(2026, 1, 5, 12, 0))
        self.assertTrue(conflicts_half_open(a, b))
        self.assertTrue(conflicts_closed(a, b))

    def test_interpretations_agree_on_clear_disjoint(self):
        a = Booking(datetime(2026, 1, 5, 9, 0), datetime(2026, 1, 5, 10, 0))
        b = Booking(datetime(2026, 1, 5, 11, 0), datetime(2026, 1, 5, 12, 0))
        self.assertFalse(conflicts_half_open(a, b))
        self.assertFalse(conflicts_closed(a, b))

    def test_interpretations_disagree_on_separating_input(self):
        a, b = SEPARATING_INPUT
        result_half_open = conflicts_half_open(a, b)
        result_closed = conflicts_closed(a, b)
        self.assertNotEqual(result_half_open, result_closed)
        # Pin down the expected direction so a future edit that silently
        # flips the semantics is caught.
        self.assertFalse(result_half_open)
        self.assertTrue(result_closed)

    def test_demonstrate_returns_expected_keys(self):
        record = demonstrate()
        expected_keys = {
            "seed_excerpt",
            "ambiguous_clause",
            "interpretations",
            "separating_input",
            "results",
        }
        self.assertEqual(set(record.keys()), expected_keys)
        self.assertEqual(len(record["interpretations"]), 2)
        self.assertEqual(record["separating_input"], SEPARATING_INPUT)
        self.assertEqual(set(record["results"].keys()), set(record["interpretations"]))


if __name__ == "__main__":
    unittest.main()
