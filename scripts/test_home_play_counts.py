#!/usr/bin/env python3
"""Starting-XI Live / Left counts and DGW match status."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

SITE = Path(__file__).resolve().parents[1] / "site"
sys.path.insert(0, str(SITE))

from fetch_home import active_pick_progress, starting_xi_picks  # noqa: E402
from live_scoring import build_match_status_by_element  # noqa: E402


def fx(**kwargs):
    row = {
        "team_h": 1,
        "team_a": 2,
        "started": False,
        "finished": False,
        "finished_provisional": False,
        "minutes": 0,
        "kickoff_time": "2026-12-19T15:00:00Z",
    }
    row.update(kwargs)
    return row


class StartingXiProgressTests(unittest.TestCase):
    def setUp(self):
        self.elements = {
            10: {"id": 10, "team": 1},
            11: {"id": 11, "team": 1},
            20: {"id": 20, "team": 2},
            30: {"id": 30, "team": 3},
        }
        self.picks = [
            {"element": 10, "position": 1, "multiplier": 1, "is_captain": False},
            {"element": 11, "position": 11, "multiplier": 2, "is_captain": True},
            {"element": 20, "position": 12, "multiplier": 0, "is_captain": False},
        ]

    def test_starting_xi_excludes_bench(self):
        self.assertEqual([p["element"] for p in starting_xi_picks(self.picks)], [10, 11])

    def test_bench_autosub_is_not_counted_as_left(self):
        fixtures = [
            fx(team_h=1, team_a=4, started=True, finished=True, finished_provisional=True, minutes=90),
            fx(team_h=2, team_a=5, started=False, finished=False, minutes=0),
        ]
        # Autosub-active list would include the bench player still to play.
        active_after_autosub = [
            {"element": 11, "position": 11, "multiplier": 2, "is_captain": True},
            {"element": 20, "position": 12, "multiplier": 1, "is_captain": False},
        ]
        status = {10: "finished", 11: "finished", 20: "scheduled"}
        in_play, to_play = active_pick_progress(self.picks, self.elements, fixtures, status)
        self.assertEqual((in_play, to_play), (0, 0))
        leaked_in, leaked_to = active_pick_progress(
            active_after_autosub, self.elements, fixtures, status
        )
        # Passing the autosub XI still ignores bench positions.
        self.assertEqual((leaked_in, leaked_to), (0, 0))

    def test_captain_still_to_play_counts_double(self):
        fixtures = [fx(team_h=1, team_a=4, started=False)]
        status = {10: "scheduled", 11: "scheduled", 20: "scheduled"}
        in_play, to_play = active_pick_progress(self.picks, self.elements, fixtures, status)
        self.assertEqual(in_play, 0)
        self.assertEqual(to_play, 3)  # 1 + captain 2

    def test_live_starter_counts_in_play_not_left(self):
        fixtures = [fx(team_h=1, team_a=4, started=True, minutes=20)]
        status = {10: "live", 11: "live"}
        in_play, to_play = active_pick_progress(self.picks, self.elements, fixtures, status)
        self.assertEqual((in_play, to_play), (3, 0))

    def test_dgw_remaining_fixture_stays_to_play(self):
        fixtures = [
            fx(team_h=1, team_a=4, started=True, finished=True, finished_provisional=True, minutes=90),
            fx(team_h=1, team_a=5, started=False, minutes=0, kickoff_time="2026-12-21T15:00:00Z"),
        ]
        elements = [{"id": 10, "team": 1}, {"id": 11, "team": 1}]
        status = build_match_status_by_element(elements, fixtures)
        self.assertEqual(status[10], "scheduled")
        in_play, to_play = active_pick_progress(self.picks[:2], self.elements, fixtures, status)
        self.assertEqual((in_play, to_play), (0, 3))


if __name__ == "__main__":
    unittest.main()
