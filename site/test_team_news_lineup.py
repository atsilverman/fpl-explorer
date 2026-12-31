#!/usr/bin/env python3
"""Checks for FPL-squad OCR validation of club lineup graphics."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

SITE = Path(__file__).resolve().parent
ROOT = SITE.parent
sys.path.insert(0, str(SITE))

from fetch_team_news import HINT, lineup_evidence, normalize_text  # noqa: E402
from team_news_lineup import (  # noqa: E402
    SHEET_MATCH_MIN,
    club_players,
    match_named_players,
    score_lineup_ocr,
)

TITLE_CARD = """
HILL DICKINSON STADIUM
TUESDAY 29 DECEMBER 8.15PM GMT
LINE UP
LINE UP
"""

XI_CARD = """
PICKFORD
O'BRIEN
TARKOWSKI
BRANTHWAITE
MYKOLENKO
GARNER
ARMSTRONG
DEWSBURY-HALL
ALCARAZ
GEORGE
JOHNSON
TRAVERS KING MAITLAND-NILES
KEANE BARRY DIBLING
HACKNEY ROHL GRAHAM
LINE UP
"""


def everton_players() -> list[dict]:
    snaps = sorted((ROOT / "snapshots").glob("bootstrap-static_*.json"), reverse=True)
    if not snaps:
        raise unittest.SkipTest("no bootstrap-static snapshot")
    bootstrap = json.loads(snaps[0].read_text(encoding="utf-8"))
    players = club_players(bootstrap, "EVE")
    if len(players) < 11:
        raise unittest.SkipTest("Everton squad missing from bootstrap")
    return players


class LineupNameBankTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.players = everton_players()

    def test_tonight_toffees_caption_is_xi_hint(self) -> None:
        caption = "Tonight’s Toffees. 🔵 #EVEMCI"
        self.assertTrue(HINT.search(normalize_text(caption)))
        self.assertEqual(lineup_evidence(caption, ""), "weak")

    def test_title_card_matches_almost_no_fpl_names(self) -> None:
        parsed = match_named_players(TITLE_CARD, self.players)
        scored = score_lineup_ocr(TITLE_CARD, self.players)
        self.assertLess(parsed["namedCount"], SHEET_MATCH_MIN)
        self.assertLess(scored["matchedCount"], SHEET_MATCH_MIN)
        self.assertLess(scored["score"], 0)

    def test_xi_card_matches_enough_fpl_names(self) -> None:
        parsed = match_named_players(XI_CARD, self.players)
        scored = score_lineup_ocr(XI_CARD, self.players)
        self.assertGreaterEqual(parsed["namedCount"], SHEET_MATCH_MIN)
        self.assertGreaterEqual(scored["matchedCount"], SHEET_MATCH_MIN)
        self.assertGreater(scored["score"], score_lineup_ocr(TITLE_CARD, self.players)["score"])


if __name__ == "__main__":
    unittest.main()
