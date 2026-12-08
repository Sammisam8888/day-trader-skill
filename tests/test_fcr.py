"""First Candle Rule: 9:15 candle levels, break with a fair value gap, retest, engulfing."""

import os
import sys
import unittest
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _fake  # noqa: E402,F401
from _fake import reset  # noqa: E402

import paper  # noqa: E402
import session as sess  # noqa: E402

T0 = int(datetime(2026, 12, 9, 9, 15, tzinfo=sess.IST).timestamp())
P = paper.clamp("fcr", {})


def bars(rows):
    """rows of (o, h, l, c), one per minute from 9:15."""
    return [paper.Bar(T0 + 60 * i, o, h, l, c, 1000) for i, (o, h, l, c) in enumerate(rows)]


FIRST = [(100.2, 101, 100.0, 100.5), (100.5, 101.5, 100, 101), (101, 102, 100.5, 101.5),
         (101.5, 101.8, 100.8, 101), (101, 101.6, 100.6, 101.2)]            # 9:15-9:19: high 102, low 100
BREAK = [(101.2, 101.9, 101.0, 101.8),                                     # a: closes under 102, high 101.9
         (101.8, 103.5, 101.7, 103.4),                                     # b: breaks 102 with a big body
         (103.4, 104.2, 102.6, 104.0)]                                     # c: low 102.6 > a.high 101.9 -> gap
RETEST = [(104.0, 104.1, 102.8, 103.0),                                    # back into the gap (top 102.6)? not yet
          (103.0, 103.1, 102.4, 102.5)]                                    # red bar inside the gap
ENGULF = [(102.45, 103.3, 102.3, 103.2)]                                   # green engulfs the red bar


class FirstCandleRule(unittest.TestCase):
    def setUp(self):
        reset()

    def test_long_on_the_engulfing_after_a_gap_break_and_retest(self):
        b = bars(FIRST + BREAK + RETEST + ENGULF)
        st = {}
        for k in range(len(FIRST) + 1, len(b)):
            sig = paper.m_fcr(b[:k], st, P)
            self.assertIsNone(sig, f"no entry before the engulfing (bar {k})")
        side, stop, target = paper.m_fcr(b, st, P)
        self.assertEqual(side, "B")
        self.assertAlmostEqual(stop, 102.3 * (1 - 0.0005), places=4)
        self.assertAlmostEqual(target - 103.2, 3 * (103.2 - stop), places=4)
        self.assertTrue(st["done"])
        self.assertIsNone(paper.m_fcr(b, st, P), "one setup a day")

    def test_a_break_without_a_gap_is_not_enough(self):
        no_gap = [BREAK[0], BREAK[1], (103.4, 104.2, 101.8, 104.0)]           # c dips back to 101.8 <= a.high
        b = bars(FIRST + no_gap + RETEST + ENGULF)
        self.assertIsNone(paper.m_fcr(b, {}, P))

    def test_a_close_through_the_gap_kills_the_setup(self):
        dead = [(104.0, 104.1, 101.0, 101.2)]                                 # closes under the gap bottom 101.9
        b = bars(FIRST + BREAK + dead + RETEST + ENGULF)
        st = {}
        self.assertIsNone(paper.m_fcr(b, st, P))
        self.assertTrue(st["done"])

    def test_short_mirror(self):
        flip = lambda rows: [(200 - o, 200 - l, 200 - h, 200 - c) for o, h, l, c in rows]   # noqa: E731
        b = bars(flip(FIRST + BREAK + RETEST + ENGULF))
        side, stop, target = paper.m_fcr(b, {}, P)
        self.assertEqual(side, "S")
        self.assertGreater(stop, b[-1].c)
        self.assertLess(target, b[-1].c)

    def test_it_is_on_the_bench_and_may_enter_before_930(self):
        for m in ("fcr", "fcr_inv", "fcr@ai"):
            self.assertIn(m, paper.MODELS)
            self.assertIn(m, paper.EARLY_MODELS)
        self.assertEqual(paper.EARLY_FROM, (9, 21))


if __name__ == "__main__":
    unittest.main()
