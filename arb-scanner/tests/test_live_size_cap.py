"""Offline tests: --maker-live-max-qty -- a cap on the size of quotes on games IN PROGRESS.

Box 11-04..11-07: all 12 Kalshi-moved failed hedges were in-play, Kalshi jumping 8-22 c on a score / break while our
live edge is 4.3-4.5 c; the pull lost by 0-61 ms or there was no pull at all. A faster cancel cannot win that, so the
size of a live quote is what bounds a pick-off (x101 ~ $75; the losers so far were 6-20 ct).

  * a live quote is cut to the cap; a pre-game quote on the same pair keeps its size
  * 0 = no cap (the old behaviour)
  * the CLI flag reaches Config

Run:  python3 -m unittest discover -s tests
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from test_maker import Base, pair  # noqa: E402

from arbscan import maker, trader  # noqa: E402


class LiveCap(Base):
    def setUp(self):
        super().setUp()
        self.cfg = trader.Config(maker=True, max_per_trade=100, min_profit=0.0, maker_in_play=("nfl",),
                                 maker_live_max_qty=20)

    def deep(self):
        return pair(k_asks=[(0.55, 1000)], pm_bids=[(0.30, 1000)], pm_asks=[(0.47, 1000)])

    def test_live_quote_cut_to_the_cap(self):
        g, pm, k = self.deep()
        g.live = True
        c = maker.price_pair(self.cfg, g, pm, k, 100, None)
        self.assertTrue(c.live)
        self.assertEqual(c.qty, 20)

    def test_pregame_quote_keeps_its_size(self):
        g, pm, k = self.deep()
        g.live = None
        c = maker.price_pair(self.cfg, g, pm, k, 100, None)
        self.assertFalse(c.live)
        self.assertGreater(c.qty, 20)

    def test_zero_is_no_cap(self):
        self.cfg.maker_live_max_qty = 0
        g, pm, k = self.deep()
        g.live = True
        self.assertGreater(maker.price_pair(self.cfg, g, pm, k, 100, None).qty, 20)

    def test_both_caps_take_the_smaller(self):
        self.cfg.maker_max_qty = 12
        g, pm, k = self.deep()
        g.live = True
        self.assertEqual(maker.price_pair(self.cfg, g, pm, k, 100, None).qty, 12)


class Cli(unittest.TestCase):
    def test_flag_reaches_config(self):
        from arbscan import __main__ as m
        seen = {}

        def fake_run(a):
            seen["v"] = a.maker_live_max_qty
        ap_args = ["run", "--maker", "--maker-live-max-qty", "20"]
        orig = m.cmd_run
        m.cmd_run = fake_run
        try:
            import argparse  # noqa: F401
            m.main(ap_args)
        except SystemExit:
            pass
        finally:
            m.cmd_run = orig
        self.assertEqual(seen.get("v"), 20.0)


if __name__ == "__main__":
    unittest.main()
