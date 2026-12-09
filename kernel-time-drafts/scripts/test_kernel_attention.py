"""Checks for kernel_attention.py against synthetic ledger observations and T3 output."""

from datetime import datetime
import importlib.util
from pathlib import Path
import sys
import unittest
from zoneinfo import ZoneInfo


SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
spec = importlib.util.spec_from_file_location("kernel_attention", SCRIPT_DIR / "kernel_attention.py")
ka = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ka)

ZONE = ZoneInfo("America/Toronto")
WINDOW = (datetime.fromisoformat("2026-11-05T00:00:00-05:00"),
          datetime.fromisoformat("2026-11-06T00:00:00-05:00"))


def obs(source, key, start, end, revision=1, **extra):
    return {"source": source, "sourceKey": key, "revision": revision, "measured": True,
            "startedAt": start, "endedAt": end, **extra}


T3 = {
    "a": {"threadId": "a", "title": "Fix booking", "project": "Client site",
          "attended": [["2026-11-05T09:00:00-05:00", "2026-11-05T09:10:00-05:00"]],
          "userMessages": ["2026-11-05T09:01:00-05:00"], "touches": []},
}


class KernelAttentionTest(unittest.TestCase):
    def run_combine(self, observations, coverage=()):
        return ka.combine(observations, T3, WINDOW, ZONE, coverage)

    def thread(self, result, thread_id):
        return next(t for t in result["threads"] if t["threadId"] == thread_id)

    def test_shared_time_counts_once_and_ledger_adds_the_rest(self):
        result = self.run_combine([
            # Same view as T3, with the ledger's milliseconds.
            obs("t3_view", "v1", "2026-11-05T14:00:00.250Z", "2026-11-05T14:10:00.900Z", threadId="a"),
            # Only in the ledger, overlapping the T3 view's end.
            obs("t3_view", "v2", "2026-11-05T14:08:00Z", "2026-11-05T14:15:00Z", threadId="a"),
        ])
        a = self.thread(result, "a")
        self.assertEqual(a["t3Minutes"], 10.0)
        self.assertEqual(a["kernelMinutes"], 15.0)
        self.assertEqual(a["attendedMinutes"], 15.0)
        self.assertEqual(a["kernelOnly"], [["2026-11-05T09:10:00-05:00", "2026-11-05T09:15:00-05:00"]])
        self.assertEqual(a["userMessages"], ["2026-11-05T09:01:00-05:00"])

    def test_latest_revision_wins_and_window_filters(self):
        result = self.run_combine([
            obs("t3_view", "v1", "2026-11-05T15:00:00Z", "2026-11-05T15:02:00Z", threadId="b"),
            obs("t3_view", "v1", "2026-11-05T15:00:00Z", "2026-11-05T15:05:00Z", revision=2, threadId="b"),
            obs("t3_view", "old", "2026-11-04T15:00:00Z", "2026-11-04T15:05:00Z", threadId="b"),
        ])
        b = self.thread(result, "b")
        self.assertIsNone(b["t3Minutes"])
        self.assertEqual(b["attendedMinutes"], 5.0)
        self.assertEqual(result["lanes"]["t3_view"], {"observations": 1, "minutes": 5.0})

    def test_autoplay_listen_needs_presence(self):
        result = self.run_combine([
            obs("t3_listen", "l1", "2026-11-05T14:12:00Z", "2026-11-05T14:14:00Z", threadId="c",
                details={"startedBy": "autoplay"}),
            obs("t3_listen", "l2", "2026-11-05T20:00:00Z", "2026-11-05T20:02:00Z", threadId="d",
                details={"startedBy": "autoplay"}),
            obs("t3_listen", "l3", "2026-11-05T21:00:00Z", "2026-11-05T21:01:00Z", threadId="e",
                details={"startedBy": "user"}),
        ])
        self.assertEqual(self.thread(result, "c")["attendedMinutes"], 2.0)
        self.assertEqual(self.thread(result, "d")["attendedMinutes"], 0)
        self.assertEqual(self.thread(result, "d")["kernelUncountedListenMinutes"], 2.0)
        self.assertEqual(self.thread(result, "e")["attendedMinutes"], 1.0)

    def test_outside_t3_lanes_and_coverage(self):
        result = self.run_combine([
            obs("send_estimate", "s1", "2026-11-05T17:00:00Z", "2026-11-05T17:00:20Z", measured=False,
                organizationId="org", details={"provider": "slack", "length": "short"}),
            obs("meeting", "m1", "2026-11-05T18:00:00Z", "2026-11-05T18:30:00Z", taskId="task"),
        ], coverage=[{
            "days": [{"day": "2026-11-05", "lanesWithTime": ["meeting"]},
                     {"day": "2026-11-06", "lanesWithTime": []}],
            "standingGaps": [{"id": "cli_turns", "applies": True}, {"id": "old", "applies": False}],
            "longMobileViews": [],
        }])
        self.assertEqual(result["outsideT3"]["send_estimate"][0]["organizationId"], "org")
        self.assertFalse(result["outsideT3"]["send_estimate"][0]["measured"])
        self.assertEqual(result["outsideT3"]["meeting"][0]["minutes"], 30.0)
        self.assertEqual([d["day"] for d in result["coverage"]["days"]], ["2026-11-05"])
        self.assertEqual([g["id"] for g in result["coverage"]["standingGaps"]], ["cli_turns"])


if __name__ == "__main__":
    unittest.main()
