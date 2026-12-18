"""Checks for agent_time.py against a small synthetic environment database."""

from contextlib import closing
from datetime import datetime
import importlib.util
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest


SCRIPT_DIR = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("agent_time", SCRIPT_DIR / "agent_time.py")
at = importlib.util.module_from_spec(spec)
spec.loader.exec_module(at)

WINDOW = tuple(datetime.fromisoformat(f"2026-11-0{d}T00:00:00-05:00") for d in (5, 6))
NOW = datetime.fromisoformat("2026-11-07T00:00:00-05:00")
POLICY = {"agentShare": 0.2, "roundUpMinutes": 5, "minimumMinutes": 0}


def t(clock):
    return f"2026-11-05T{clock}:00.000Z"


def output(**threads):
    return {"window": ["a", "b"], "threads": {
        name: {"title": title, "parent": parent, "runs": [[t(a), t(b)] for a, b in runs]}
        for name, (title, parent, runs) in threads.items()}}


def by_ref(result):
    return {task["ref"]: task for task in result["tasks"]}


class CollectRuns(unittest.TestCase):
    def collect(self, runs, items=(), native=()):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "state.sqlite"
            with closing(sqlite3.connect(path)) as db:
                db.executescript("""
                    CREATE TABLE orchestration_v2_projection_threads (thread_id, title, payload_json);
                    CREATE TABLE orchestration_v2_projection_runs (run_id, thread_id, status,
                      requested_at, completed_at, payload_json);
                    CREATE TABLE orchestration_v2_projection_turn_items (run_id, thread_id, updated_at,
                      payload_json);
                    CREATE TABLE orchestration_v2_projection_subagents (thread_id, child_thread_id,
                      origin, status, started_at, completed_at);""")
                lineage = lambda p, r: json.dumps({"lineage": {"parentThreadId": p, "relationshipToParent": r}})
                db.executemany("INSERT INTO orchestration_v2_projection_threads VALUES (?, ?, ?)", [
                    ("root", "Root", "{}"), ("child", "Child", lineage("root", "subagent")),
                    ("fork", "Fork", lineage("root", "fork")),
                    ("remote", "Remote", json.dumps({"delegatedFrom": {"threadId": "elsewhere"}}))])
                db.executemany("INSERT INTO orchestration_v2_projection_runs VALUES (?, ?, ?, ?, ?, ?)", [
                    (f"r{i}", thread, status, start, end, json.dumps({"startedAt": started, "userMessageId": (message or [None])[0]}))
                    for i, (thread, status, start, end, started, *message) in enumerate(runs)])
                db.executemany("INSERT INTO orchestration_v2_projection_turn_items VALUES (?, ?, ?, ?)", [
                    (run, thread, at_, json.dumps({"startedAt": start})) for run, thread, at_, start in items])
                db.executemany("INSERT INTO orchestration_v2_projection_subagents VALUES (?, ?, ?, ?, ?, ?)", native)
                db.commit()
            with at.connect(path) as db:
                return at.collect_runs(db, WINDOW, NOW)

    def total(self, result, thread):
        return sum(at.minutes(at.parse(b) - at.parse(a)) for a, b in result["threads"][thread]["runs"])

    def test_idle_gaps_are_capped(self):
        # 10 active minutes, then six silent hours.
        result = self.collect([("root", "completed", t("12:00"), t("18:10"), t("12:00"))],
                              [("r0", "root", t("12:10"), None)])
        self.assertEqual(self.total(result, "root"), 25)

    def test_an_items_start_counts_as_activity(self):
        result = self.collect([("root", "completed", t("12:00"), t("12:40"), t("12:00"))],
                              [("r0", "root", t("12:40"), t("12:20"))])
        self.assertEqual(self.total(result, "root"), 30)

    def test_native_subagent_continues_after_its_parents_run(self):
        native = lambda child, status: ("root", child, "provider_native", status, t("12:02"), t("12:30"))
        result = self.collect([("root", "completed", t("12:00"), t("12:05"), t("12:00"))],
                              [(None, "native", t("12:16"), None)],
                              [native("native", "completed"), native("stopped", "cancelled")])
        self.assertEqual(self.total(result, "native"), 28)
        self.assertEqual(result["threads"]["native"]["parent"], "root")
        self.assertNotIn("stopped", result["threads"])

    def test_cancelled_runs_without_activity_and_never_started_runs_are_left_out(self):
        result = self.collect([("root", "cancelled", t("12:00"), t("12:10"), t("12:00")),
                               ("child", "completed", t("12:00"), t("12:10"), None)])
        self.assertEqual(result["threads"], {})
        self.assertEqual(result["excludedMinutes"], 10)

    def test_a_run_cut_off_by_a_restart_counts_until_it_stopped(self):
        # T3 marks runs in progress as cancelled when it restarts.
        result = self.collect([("root", "cancelled", t("12:00"), t("14:00"), t("12:00"))],
                              [("r0", "root", t("12:10"), None), ("r0", "root", t("12:20"), None)])
        self.assertEqual(self.total(result, "root"), 35)
        self.assertEqual(result["excludedMinutes"], 0)

    def test_interrupted_and_failed_runs_count(self):
        result = self.collect([("root", "interrupted", t("12:00"), t("12:10"), t("12:00")),
                               ("child", "failed", t("12:00"), t("12:04"), t("12:00"))])
        self.assertEqual((self.total(result, "root"), self.total(result, "child")), (10, 4))

    def test_scheduled_only_threads_are_marked(self):
        run = lambda thread, message: (thread, "completed", t("12:00"), t("12:05"), t("12:00"), message)
        result = self.collect([run("root", "scheduled-task-message:1"), run("fork", "scheduled-task-message:2"),
                               run("fork", "typed"),
                               ("root", "cancelled", t("13:00"), t("13:05"), None, "typed")])
        self.assertTrue(result["threads"]["root"]["scheduledOnly"])
        self.assertFalse(result["threads"]["fork"]["scheduledOnly"])

    def test_window_clips_and_open_run_counts_to_its_last_activity(self):
        result = self.collect([("root", "completed", t("04:50"), t("05:05"), t("04:50")),
                               ("child", "running", t("12:00"), None, t("12:00"))])
        self.assertEqual(self.total(result, "root"), 5)
        self.assertEqual(self.total(result, "child"), 15)

    def test_only_delegated_children_join_the_parent(self):
        run = ("completed", t("12:00"), t("12:05"), t("12:00"))
        result = self.collect([("child", *run), ("fork", *run), ("remote", *run)])
        self.assertEqual(result["threads"]["remote"]["parent"], "elsewhere")
        self.assertEqual(result["threads"]["child"]["parent"], "root")
        self.assertIsNone(result["threads"]["fork"]["parent"])


class Allocate(unittest.TestCase):
    def run_plan(self, runs, *tasks, **extra):
        return at.allocate([runs], {"tasks": list(tasks), **extra}, POLICY)

    def test_parallel_children_count_each_clock_minute_once(self):
        runs = output(root=("Root", None, [("12:00", "13:00")]),
                      c1=("Explore", "root", [("12:10", "12:50")]),
                      c2=("Build", "root", [("12:30", "13:40")]))
        task = by_ref(self.run_plan(runs, {"ref": "a", "attentionMinutes": 8, "threads": ["root"]}))["a"]
        self.assertEqual((task["agentMinutes"], task["agentShareMinutes"], task["durationMinutes"]), (100, 20, 30))

    def test_separate_workstreams_each_count(self):
        runs = output(x=("X", None, [("12:00", "13:00")]), y=("Y", None, [("12:00", "13:00")]))
        result = by_ref(self.run_plan(runs, {"ref": "a", "threads": ["x"]}, {"ref": "b", "threads": ["y"]}))
        self.assertEqual([result[r]["agentMinutes"] for r in "ab"], [60, 60])

    def test_shared_thread_splits_and_a_named_child_takes_its_minutes(self):
        runs = output(root=("Sprint", None, [("12:00", "13:00")]),
                      c=("Review ABC-2 fix", "root", [("12:00", "12:30")]))
        result = by_ref(self.run_plan(runs, {"ref": "a", "key": "ABC-1", "threads": ["root"]},
                                      {"ref": "b", "key": "ABC-2", "threads": ["root"]}))
        self.assertEqual((result["a"]["agentMinutes"], result["b"]["agentMinutes"]), (15, 45))

    def test_child_linked_to_its_own_task_is_not_billed_to_the_parent_too(self):
        runs = output(root=("Root", None, [("12:00", "13:00")]), c=("Fix", "root", [("12:00", "12:40")]))
        result = by_ref(self.run_plan(runs, {"ref": "a", "threads": ["root"]}, {"ref": "b", "threads": ["c"]}))
        self.assertEqual((result["a"]["agentMinutes"], result["b"]["agentMinutes"]), (20, 40))

    def test_handoff_between_tasks_on_one_thread(self):
        runs = output(root=("Root", None, [("12:00", "13:00")]))
        result = by_ref(self.run_plan(
            runs, {"ref": "a", "threads": [{"threadId": "root", "to": t("12:20")}]},
            {"ref": "b", "threads": [{"threadId": "root", "from": t("12:20")}]}))
        self.assertEqual((result["a"]["agentMinutes"], result["b"]["agentMinutes"]), (20, 40))

    def test_recorded_time_is_excluded_and_gives_an_exact_top_up(self):
        runs = output(root=("Root", None, [("12:00", "14:00")]))
        task = {"ref": "a", "attentionMinutes": 3.2, "threads": ["root"], "recorded": [[t("12:00"), t("13:00")]]}
        result = by_ref(self.run_plan(runs, task))["a"]
        self.assertEqual((result["agentMinutes"], result["durationMinutes"]), (60, 16))
        small = by_ref(self.run_plan(runs, {**task, "attentionMinutes": 0, "recorded": [[t("12:00"), t("13:40")]]}))["a"]
        self.assertEqual(small["durationMinutes"], 0)

    def test_a_childs_recorded_time_never_falls_back_to_the_parent(self):
        runs = output(root=("Root", None, [("12:00", "13:00")]), c=("Fix", "root", [("12:00", "12:40")]))
        result = by_ref(self.run_plan(runs, {"ref": "a", "threads": ["root"]},
                                      {"ref": "b", "threads": ["c"], "recorded": [[t("12:00"), t("12:40")]]}))
        self.assertEqual((result["a"]["agentMinutes"], result["b"]["agentMinutes"]), (20, 0))

    def test_open_draft_coverage_is_excluded_without_top_up_rules(self):
        runs = output(root=("Root", None, [("12:00", "13:00")]))
        task = by_ref(self.run_plan(runs, {"ref": "a", "threads": ["root"],
                                           "drafted": [[t("12:00"), t("12:50")]]}))["a"]
        self.assertEqual((task["agentMinutes"], task["topUp"], task["durationMinutes"]), (10, False, 5))

    def test_child_key_finds_a_task_that_does_not_claim_the_parent(self):
        runs = output(root=("Root", None, [("12:00", "13:00")]),
                      c=("ABC-2: copy", "root", [("12:00", "12:30")]))
        result = by_ref(self.run_plan(runs, {"ref": "a", "key": "ABC-1", "threads": ["root"]},
                                      {"ref": "b", "key": "ABC-2"}))
        self.assertEqual((result["a"]["agentMinutes"], result["b"]["agentMinutes"]), (30, 30))

    def test_an_earlier_assignments_recorded_time_does_not_erase_later_work(self):
        runs = output(root=("Root", None, [("12:00", "13:00")]))
        result = by_ref(self.run_plan(
            runs, {"ref": "a", "threads": [{"threadId": "root", "to": t("12:20")}],
                   "recorded": [[t("12:00"), t("13:00")]]},
            {"ref": "b", "threads": [{"threadId": "root", "from": t("12:20")}]}))
        self.assertEqual((result["a"]["agentMinutes"], result["b"]["agentMinutes"]), (0, 40))

    def test_a_partial_claim_reports_the_rest_as_unmapped(self):
        runs = output(root=("Root", None, [("12:00", "13:00")]), c=("Help", "root", [("12:00", "13:00")]))
        result = self.run_plan(runs, {"ref": "a", "threads": [{"threadId": "root", "to": t("12:20")}]})
        self.assertEqual(result["unmappedThreads"][0]["agentMinutes"], 40)

    def test_totals_reconcile(self):
        runs = output(x=("X", None, [("12:00", "12:30")]))
        totals = self.run_plan(runs, {"ref": "a", "attentionMinutes": 7, "threads": ["x"]},
                               {"ref": "b", "attentionMinutes": 3, "recorded": [[t("09:00"), t("09:30")]]})["totals"]
        self.assertEqual(totals["attentionMinutes"] + totals["agentShareMinutes"] - totals["droppedMinutes"]
                         + totals["roundingMinutes"], totals["durationMinutes"])
        self.assertEqual((totals["droppedMinutes"], totals["durationMinutes"]), (3, 15))

    def test_a_claimed_child_of_an_ignored_thread_still_counts(self):
        runs = output(root=("Nightly", None, [("12:00", "13:00")]), c=("Fix", "root", [("12:00", "12:40")]))
        result = self.run_plan(runs, {"ref": "a", "threads": ["c"]}, ignoreThreads=["root"])
        self.assertEqual(by_ref(result)["a"]["agentMinutes"], 40)
        self.assertEqual(result["unmappedThreads"], [])

    def test_an_ignored_workstream_is_not_billed_through_a_childs_title(self):
        runs = output(root=("Nightly", None, [("12:00", "13:00")]), c=("ABC-2", "root", [("12:00", "12:40")]))
        result = self.run_plan(runs, {"ref": "b", "key": "ABC-2"}, ignoreThreads=["root"])
        self.assertEqual(result["totals"]["agentMinutes"], 0)

    def test_a_title_does_not_extend_an_explicit_link(self):
        runs = output(root=("Root", None, [("12:00", "12:01")]), c=("ABC-2", "root", [("12:00", "13:00")]))
        result = self.run_plan(runs, {"ref": "b", "key": "ABC-2", "recorded": [[t("12:00"), t("12:20")]],
                                      "threads": [{"threadId": "c", "to": t("12:20")}]})
        self.assertEqual(result["totals"]["agentMinutes"], 0)
        self.assertEqual(result["unmappedThreads"][0]["agentMinutes"], 40)

    def test_unmapped_ignored_and_unknown_threads_are_reported(self):
        runs = output(x=("X", None, [("12:00", "12:30")]), y=("Y", None, [("12:00", "13:00")]))
        result = self.run_plan(runs, {"ref": "a", "threads": ["gone"]}, ignoreThreads=["y"])
        self.assertEqual([u["threadId"] for u in result["unmappedThreads"]], ["x"])
        self.assertEqual(result["unknownThreads"], ["gone"])

    def test_thread_in_two_environments_counts_once(self):
        runs = output(x=("X", None, [("12:00", "12:20")]))
        other = output(x=("X", None, [("12:10", "12:30")]))
        result = at.allocate([runs, other], {"tasks": [{"ref": "a", "threads": ["x"]}]}, POLICY)
        self.assertEqual(by_ref(result)["a"]["agentMinutes"], 30)


class Policy(unittest.TestCase):
    def test_rounding(self):
        self.assertEqual([at.billed(raw, False, POLICY) for raw in (0, 0.2, 5, 5.1)], [0, 5, 5, 10])
        self.assertEqual([at.billed(raw, True, POLICY) for raw in (4.9, 5, 5.1)], [0, 5, 6])
        self.assertEqual(at.billed(6, False, {**POLICY, "minimumMinutes": 15}), 15)

    def test_bad_policies_are_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "policy.json"
            for text in ('{"agentShare": 10}', '{"agentShare": true}', '{"agentShare": NaN}', "{}", "[]",
                         '{"agentShare": 0.2, "roundUpMinutes": true}'):
                path.write_text(text)
                with self.subTest(text), self.assertRaises(ValueError):
                    at.load_policy(path)


if __name__ == "__main__":
    unittest.main()
