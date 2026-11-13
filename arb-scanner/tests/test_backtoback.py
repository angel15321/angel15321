"""[11-12] #203 OKC @ POR: the same matchup on 11-10 and 11-11 (a back-to-back) shared ONE game key, so the live 11-10
Polymarket spread was 'hedged' with the 11-11 Kalshi spread and both legs lost (-$8.12). Games now carry their US
Eastern date; and a quote claiming an impossibly large edge (that one claimed 61 c a pair) is refused."""
import datetime as dt
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from test_maker import Base, pair  # noqa: E402
from test_nba import SPREAD, side  # noqa: E402

from arbscan import kalshi, maker, polymarket, scanner  # noqa: E402

UTC = dt.timezone.utc


def pm_event(day, start):
    return {"slug": f"nba-okc-por-{day}", "startTime": start, "live": False}


class BackToBackTests(unittest.TestCase):
    def kalshi_games(self):
        mk = {"KXNBAGAME": [{"event_ticker": f"KXNBAGAME-26NOV{d}OKCPOR", "ticker": f"KXNBAGAME-26NOV{d}OKCPOR-POR",
                             "occurrence_datetime": occ} for d, occ in (("10", "2026-11-11T07:00:00Z"),
                                                                         ("11", "2026-11-12T06:00:00Z"))],
              "KXNBASPREAD": [], "KXNBATOTAL": []}
        with mock.patch.object(kalshi, "_markets", side_effect=lambda s: mk[s]), \
                mock.patch.object(kalshi, "fee_models", return_value={s: polymarket.poly_model({}) for s in mk}), \
                mock.patch.object(kalshi, "fetch_books", return_value={}):
            return kalshi.fetch(dt.datetime(2026, 11, 13, tzinfo=UTC), sport="nba")

    def pm_games(self):
        spread = dict(SPREAD, slug="asc-nba-okc-por-pos-16pt5", line=16.5,
                      marketSides=[side("okc", True, "away"), side("por", False, "home")])
        out = {}
        for day, start in (("2026-11-10", "2026-11-11T04:00:00Z"), ("2026-11-11", "2026-11-12T03:00:00Z")):
            g, cs = polymarket.parse_event(pm_event(day, start), [spread], sport="nba")
            if g:
                g.contracts = cs
                out[g.key] = g
        return out

    def test_two_nights_two_games_on_both_venues(self):
        ks = self.kalshi_games()
        self.assertEqual(sorted(ks), ["nba:OKC@POR:2026-11-10", "nba:OKC@POR:2026-11-11"])
        self.assertEqual(kalshi.ticker_day("26NOV10OKCPOR"), "2026-11-10")
        # Polymarket's 04:00Z 11-11 start = 23:00 ET 11-10 = Kalshi's 26NOV10
        self.assertEqual(polymarket.event_day(pm_event("2026-11-10", None), dt.datetime(2026, 11, 11, 4, tzinfo=UTC)), "2026-11-10")
        self.assertEqual(polymarket.event_day(pm_event("2026-11-10", None), None), "2026-11-10")

    def test_merge_never_mixes_the_nights(self):
        ks, ps = self.kalshi_games(), self.pm_games()
        with mock.patch.object(polymarket, "fetch", side_effect=lambda h, f, sp: ps if sp == "nba" else {}), \
                mock.patch.object(kalshi, "fetch", side_effect=lambda h, d, sp: ks if sp == "nba" else {}):
            snap = scanner.snapshot(sports=("nba",))
        self.assertEqual(len(snap.games), 2)
        for g in snap.games:
            days = {c.game for c in g.contracts}
            self.assertEqual(days, {g.key}, "a game holds contracts from another night")


class MaxEdgeTests(Base):
    def test_a_61c_pair_is_a_mispairing_not_an_arb(self):
        g, pm, k = pair(pm_bids=((0.02, 100),), pm_asks=((0.05, 100),), k_asks=((0.36, 100),))   # #203's prices
        self.assertIsNone(maker.price_pair(self.cfg, g, pm, k, 20, None))
        self.cfg.maker_max_edge = 0.0                                                            # off = the old behaviour
        self.assertGreater(maker.price_pair(self.cfg, g, pm, k, 20, None).edge, 0.5)

    def test_an_ordinary_edge_still_quotes(self):
        g, pm, k = pair()
        c = maker.price_pair(self.cfg, g, pm, k, 20, None)
        self.assertIsNotNone(c)
        self.assertLess(c.edge, 0.15)

    def test_a_30c_late_game_edge_is_still_quoted(self):
        g, pm, k = pair(pm_bids=((0.30, 100),), pm_asks=((0.40, 100),), k_asks=((0.36, 100),))
        c = maker.price_pair(self.cfg, g, pm, k, 20, None)
        self.assertIsNotNone(c)
        self.assertTrue(0.15 < c.edge < 0.50, c.edge)


if __name__ == "__main__":
    unittest.main()
