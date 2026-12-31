"""Exercise the CLI across sessions without using a real profile or service."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest

CLI = Path(__file__).resolve().parents[1] / "scripts" / "log_bug.py"
THREAD = "t3-thread://v2/environment/thread-id"
SLACK = "https://example.slack.com/archives/C123/p1700000000000000"


class LogBugTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.db = self.home / ".agents" / "state" / "log-bug" / "bugs.sqlite3"

    def invoke(self, *args, report=None, fail=False, cwd=None):
        run = subprocess.run(
            [sys.executable, "-B", str(CLI), *args], text=True, capture_output=True,
            env={"HOME": str(self.home), "PATH": os.defpath}, cwd=cwd or self.home,
            input=json.dumps(report) if report is not None else "", timeout=15,
        )
        if fail:
            self.assertNotEqual(run.returncode, 0)
            self.assertFalse(run.stdout)
            self.assertNotIn("Traceback", run.stderr)
            return run.stderr
        self.assertEqual(run.returncode, 0, run.stderr)
        return json.loads(run.stdout)

    def test_description_only_across_projects_and_processes(self):
        title = "Checkout loses discount when switching products"
        result = self.invoke("add", report={"title": title})
        self.assertEqual(result, {"id": "BUG-0001", "title": title})
        another = self.home / "different-project"
        another.mkdir()
        bug = self.invoke("show", result["id"], cwd=another)
        self.assertEqual(bug["basis"], "reported")
        self.assertEqual(datetime.fromisoformat(bug["logged_at"]).utcoffset(), timedelta(0))
        self.assertIsNone(bug["expected"])
        self.assertIsNone(bug["project"])
        self.assertEqual(bug["sources"], [])
        self.assertEqual(stat.S_IMODE(self.db.parent.stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE(self.db.stat().st_mode), 0o600)

    def test_two_symptoms_from_one_thread(self):
        common = {"sources": [THREAD], "project": "Shop"}
        one = self.invoke("add", report=dict(common, title="Totals stale", basis="observed",
                          trigger="Remove item", actual="Total unchanged",
                          expected="Deduct the removed item's price", skills=["test-engineer"]))
        two = self.invoke("add", report=dict(common, title="Button gone"))
        self.assertNotEqual(one["id"], two["id"])
        self.assertEqual(self.invoke("list", "--limit", "1")[0]["id"], two["id"])
        self.assertEqual(len(self.invoke("search", THREAD)), 2)
        bug = self.invoke("show", one["id"])
        self.assertEqual(bug["basis"], "observed")
        self.assertEqual(bug["sources"], [THREAD])
        self.assertEqual(bug["trigger"], "Remove item")
        self.assertEqual(bug["actual"], "Total unchanged")
        self.assertEqual(bug["skills"], ["test-engineer"])
        self.assertEqual(self.invoke("search", "deduct")[0]["id"], one["id"])

    def test_slack_summary_and_unavailable_message(self):
        report = {"title": "Reminder missing", "sources": [SLACK + "?key=discard#private",
                  SLACK, THREAD], "context": "Happens on the second sign-in."}
        self.invoke("add", report=report)
        bug = self.invoke("show", "1")
        self.assertEqual(bug["sources"], [SLACK, THREAD])
        self.assertNotIn(b"discard", self.db.read_bytes())
        self.assertEqual(self.invoke("search", "SIGN-IN")[0]["id"], bug["id"])
        pending = {"title": "Slack report awaiting details", "context": "Link unavailable",
                   "sources": [SLACK]}
        self.invoke("add", report=pending)
        bug = self.invoke("show", "bug-0002")
        self.assertEqual(bug["context"], pending["context"])
        self.assertIsNone(bug["actual"])
        self.assertEqual(bug["sources"], [SLACK])

    def test_reply_keeps_only_the_slack_parent_timestamp(self):
        reply = SLACK + "?thread_ts=1699999999.123456"
        links = [reply + "&token=discard", SLACK + "?thread_ts=discard",
                 "https://example.org/issue?thread_ts=1699999999.123456"]
        self.invoke("add", report={"title": "Reply", "sources": links})
        self.assertEqual(self.invoke("show", "1")["sources"],
                         [reply, SLACK, "https://example.org/issue"])
        self.assertNotIn(b"discard", self.db.read_bytes())

    def test_lookup_is_literal_and_scoped(self):
        self.assertEqual(self.invoke("list"), [])
        for project in ("Café", "Bookshop"):
            self.invoke("add", report={"project": project, "title": "Price stuck at 10%"})
        self.assertEqual(len(self.invoke("search", "%", "--project", "CAFÉ")), 1)
        self.assertEqual(len(self.invoke("list", "--project", "bookshop")), 1)
        self.assertEqual(self.invoke("search", "' OR 1=1 --"), [])
        for args in [("show", "BUG-9000"), ("show", "invalid"), ("list", "--limit", "0")]:
            self.invoke(*args, fail=True)
        self.assertEqual(len(self.invoke("list")), 2)

    def test_bad_input_writes_nothing_and_does_not_echo_payload(self):
        for data in [{"title": None}, {"title": ""}, {"title": "a" * 201},
                     {"transcript": "hidden"}, {"context": "first\nsecond"},
                     {"actual": "Bearer hidden"}, {"sources": "hidden"},
                     {"sources": ["https://user:hidden@example.org"]},
                     {"sources": ["file:///hidden"]}, {"basis": "assumed"}]:
            error = self.invoke("add", report={"title": "Report", **data}, fail=True)
            self.assertNotIn("hidden", error)
        self.assertFalse(self.db.exists())

    def test_concurrent_profiles_get_distinct_ids(self):
        def save(i):
            return self.invoke("add", report={"title": f"Report {i}"})["id"]
        with ThreadPoolExecutor(max_workers=4) as workers:
            ids = list(workers.map(save, range(6)))
        self.assertEqual(len(set(ids)), 6)
        self.assertEqual(len(self.invoke("list")), 6)

    def test_symlink_cannot_redirect_a_write(self):
        other = self.home / "other"
        other.write_text("unchanged")
        self.db.parent.mkdir(parents=True)
        self.db.symlink_to(other)
        self.invoke("add", report={"title": "Report"}, fail=True)
        self.assertEqual(other.read_text(), "unchanged")


if __name__ == "__main__":
    unittest.main()
