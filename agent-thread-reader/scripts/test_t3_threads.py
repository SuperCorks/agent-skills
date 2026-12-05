"""Isolated regression checks for deep-link resolution and transcript reading."""

import importlib.util
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import tempfile
import unittest


SCRIPT_DIR = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("t3_threads", SCRIPT_DIR / "t3-threads.py")
t3 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(t3)


class T3ThreadsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name).resolve()
        self.env = dict(os.environ, HOME=str(self.home))
        self.env.pop("T3CODE_HOME", None)
        self.link = "t3cork://app/environment-a/thread-a"
        self.db = self.make_store(self.home / ".t3-fork/userdata")

    def make_store(self, state, environment="environment-a", native_provider="claudeAgent"):
        state.mkdir(parents=True)
        (state / "environment-id").write_text(environment)
        path = state / "state.sqlite"
        db = sqlite3.connect(path)
        db.executescript("""
            CREATE TABLE projection_threads (thread_id TEXT, project_id TEXT, title TEXT, created_at TEXT, updated_at TEXT, archived_at TEXT, deleted_at TEXT);
            CREATE TABLE projection_projects (project_id TEXT, title TEXT, workspace_root TEXT);
            CREATE TABLE projection_thread_messages (message_id TEXT, thread_id TEXT, role TEXT, text TEXT, created_at TEXT, attachments_json TEXT);
            CREATE TABLE projection_thread_sessions (thread_id TEXT, provider_name TEXT, provider_instance_id TEXT, provider_thread_id TEXT, provider_session_id TEXT);
            CREATE TABLE provider_session_runtime (thread_id TEXT, provider_name TEXT, provider_instance_id TEXT, resume_cursor_json TEXT);
            INSERT INTO projection_projects VALUES ('project-a', 'Example', '/workspace/example');
            INSERT INTO projection_threads VALUES ('thread-a', 'project-a', 'Find the missing event', '2026-10-01', '2026-10-03', '2026-10-03', NULL);
            INSERT INTO projection_thread_messages VALUES ('3', 'thread-a', 'assistant', 'Found the mapping.', '2026-10-03', '[]');
            INSERT INTO projection_thread_messages VALUES ('1', 'thread-a', 'user', 'Find the event.', '2026-10-01', '[{"id":"image-a"}]');
            INSERT INTO projection_thread_messages VALUES ('2', 'thread-a', 'reasoning', 'Separate reasoning.', '2026-10-02', '[]');
        """)
        cursor = {"threadId": "thread-a", "resume": "native-claude-a"} if native_provider == "claudeAgent" else {"threadId": "native-codex-a"}
        db.execute("INSERT INTO projection_thread_sessions VALUES (?, ?, ?, NULL, NULL)", ("thread-a", native_provider, "account-a"))
        db.execute("INSERT INTO provider_session_runtime VALUES (?, ?, ?, ?)", ("thread-a", native_provider, "account-a", json.dumps(cursor)))
        db.commit()
        db.close()
        return path

    def run_reader(self, *args, ok=True, shell=True):
        command = ["bash", str(SCRIPT_DIR / "agent-threads.sh")] if shell else ["python3", str(SCRIPT_DIR / "t3-threads.py")]
        result = subprocess.run([*command, *args], env=self.env, cwd=self.home, capture_output=True, text=True)
        if ok:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0)
        return result

    def make_v2_store(self, state):
        """A statev2.sqlite beside state.sqlite, with the stale legacy table T3 leaves in it."""
        path = state / "statev2.sqlite"
        db = sqlite3.connect(path)
        db.executescript("""
            CREATE TABLE projection_threads (thread_id TEXT, project_id TEXT, title TEXT, created_at TEXT, updated_at TEXT, archived_at TEXT, deleted_at TEXT);
            CREATE TABLE projection_projects (project_id TEXT, title TEXT, workspace_root TEXT);
            CREATE TABLE orchestration_v2_projection_threads (thread_id TEXT, project_id TEXT, title TEXT, created_at TEXT, updated_at TEXT, archived_at TEXT, deleted_at TEXT, payload_json TEXT);
            CREATE TABLE orchestration_v2_projection_messages (message_id TEXT, thread_id TEXT, role TEXT, streaming INTEGER, created_at TEXT, payload_json TEXT);
            CREATE TABLE projection_thread_messages (message_id TEXT, thread_id TEXT, role TEXT, text TEXT, created_at TEXT, attachments_json TEXT);
            CREATE TABLE orchestration_v2_legacy_imports (thread_id TEXT, transcript_imported_at TEXT);
            CREATE TABLE orchestration_v2_projection_turn_items (turn_item_id TEXT, thread_id TEXT, type TEXT, updated_at TEXT, payload_json TEXT);
            CREATE TABLE orchestration_v2_projection_provider_threads (provider_thread_id TEXT, thread_id TEXT, provider TEXT, provider_instance_id TEXT, last_run_ordinal INTEGER, updated_at TEXT, payload_json TEXT);
            INSERT INTO projection_threads VALUES ('stale-only', 'project-a', 'Legacy row T3 stopped updating', '2026-10-01', '2026-10-18', NULL, NULL);
            INSERT INTO projection_projects VALUES ('project-a', 'Example', '/workspace/example');
        """)
        top = json.dumps({"lineage": {"relationshipToParent": None}})
        sub = json.dumps({"lineage": {"relationshipToParent": "subagent"}})
        db.executemany("INSERT INTO orchestration_v2_projection_threads VALUES (?, 'project-a', ?, ?, ?, NULL, NULL, ?)", [
            ("thread-a", "Find the missing event", "2026-10-01", "2026-12-01", top),
            ("thread-b", "Plan the release", "2026-12-02", "2026-12-04", top),
            ("thread-sub", "Reviewer child", "2026-12-02", "2026-12-03", sub),
        ])
        def message(mid, role, text, created, streaming=0, attachments=(), created_by=None):
            payload = {"text": text, "attachments": list(attachments)}
            if created_by:
                payload["createdBy"] = created_by
            return (mid, "thread-b", role, streaming, created, json.dumps(payload))
        db.executemany("INSERT INTO orchestration_v2_projection_messages VALUES (?, ?, ?, ?, ?, ?)", [
            message("m2", "assistant", "Release plan drafted.", "2026-12-03"),
            message("m1", "user", "Plan the release.", "2026-12-02", attachments=[{"id": "image-b"}]),
            message("m3", "assistant", "Partial stream", "2026-12-04", streaming=1),
            message("m4", "user", "Delegated task finished.", "2026-12-03T06:00", created_by="agent"),
        ])
        # thread-b was imported from v1: its legacy reasoning (and a not-yet-imported message) live only in projection_thread_messages.
        db.execute("INSERT INTO orchestration_v2_legacy_imports VALUES ('thread-b', '2026-12-04')")
        db.executemany("INSERT INTO projection_thread_messages VALUES (?, 'thread-b', ?, ?, ?, '[]')", [
            ("m1", "user", "Plan the release.", "2026-12-02"),
            ("l1", "reasoning", "Legacy reasoning.", "2026-12-02T06:00"),
            ("l2", "assistant", "Legacy reply not yet imported.", "2026-12-03T03:00"),
        ])
        db.execute("INSERT INTO orchestration_v2_projection_threads VALUES ('thread-fork', 'project-a', 'Forked plan', '2026-12-05', '2026-12-05', NULL, NULL, ?)",
                   (json.dumps({"lineage": {"relationshipToParent": "fork"}, "forkedFrom": {"type": "run", "threadId": "thread-b"}}),))
        db.execute("INSERT INTO orchestration_v2_projection_threads VALUES ('thread-side', 'project-a', 'Side chat', '2026-12-05', '2026-12-05', NULL, NULL, ?)",
                   (json.dumps({"lineage": {"relationshipToParent": "fork", "parentThreadId": "thread-b"}, "forkedFrom": None}),))
        db.execute("INSERT INTO projection_thread_messages VALUES ('l3', 'thread-b', 'user', 'Legacy note with a file.', '2026-12-01', '[{\"id\": \"f\"}]')")
        db.execute("INSERT INTO orchestration_v2_projection_turn_items VALUES ('ti-1', 'thread-b', 'reasoning', '2026-12-02T12:00', ?)",
                   (json.dumps({"text": "Thinking about the release.", "startedAt": "2026-12-02T12:00"}),))
        provider = {"driver": "codex", "nativeThreadRef": {"driver": "codex", "nativeId": "native-codex-b"}}
        db.execute("INSERT INTO orchestration_v2_projection_provider_threads VALUES ('pt-b', 'thread-b', 'codex', 'account-b', 2, '2026-12-04', ?)", (json.dumps(provider),))
        db.commit()
        db.close()
        return path

    def test_v2_store_is_read_and_preferred_over_state_sqlite(self):
        v2 = self.make_v2_store(self.db.parent)
        with closing(sqlite3.connect(self.db)) as v1:  # an older copy of the hidden child in state.sqlite
            v1.execute("INSERT INTO projection_threads VALUES ('thread-sub', 'project-a', 'Reviewer child', '2026-12-02', '2026-12-03', NULL, NULL)")
            v1.commit()
        rows = [json.loads(line) for line in self.run_reader("inventory").stdout.splitlines()]
        ids = [row["thread_id"] for row in rows if row["source"] == "t3-code"]
        self.assertEqual(ids.count("thread-a"), 1)
        self.assertEqual(next(row for row in rows if row.get("thread_id") == "thread-a")["db"], str(v2))
        self.assertIn("thread-b", ids)
        self.assertNotIn("thread-sub", ids)
        self.assertNotIn("stale-only", ids)
        with_children = self.run_reader("inventory", "--include-subagents").stdout
        self.assertEqual(with_children.count('"thread_id": "thread-sub"'), 1)
        self.assertNotIn("Reviewer child", self.run_reader("subjects", "--source", "t3-code", "--limit", "10").stdout)
        self.assertIn("Reviewer child", self.run_reader("subjects", "--source", "t3-code", "--limit", "10", "--include-subagents").stdout)
        self.run_reader("inventory", "--bogus", ok=False)
        record = json.loads(self.run_reader("resolve", "--link", self.link).stdout)
        self.assertEqual(record["db"], str(v2))
        self.assertEqual(record["native_session_id"], "native-claude-a")  # only state.sqlite maps this older thread

    def test_long_provider_native_thread_ids_are_accepted(self):
        v2 = self.make_v2_store(self.db.parent)
        child = "thread:delegated-task:command%3Amcp%3A" + "a" * 200
        with closing(sqlite3.connect(v2)) as db:
            db.execute("INSERT INTO orchestration_v2_projection_threads VALUES (?, 'project-a', 'Delegated child', '2026-12-02', '2026-12-03', NULL, NULL, ?)",
                       (child, json.dumps({"lineage": {"relationshipToParent": "subagent"}})))
            db.commit()
        record = json.loads(self.run_reader("resolve", "--thread", child, "--db", str(v2)).stdout)
        self.assertEqual(record["title"], "Delegated child")
        self.run_reader("resolve", "--thread", "bad/id", "--db", str(v2), ok=False)
        from urllib.parse import quote
        linked = json.loads(self.run_reader("resolve", "--link", "t3cork://app/environment-a/" + quote(child, safe="")).stdout)
        self.assertEqual(linked["thread_id"], child)
        raw = json.loads(self.run_reader("resolve", "--link", "t3cork://app/environment-a/" + child).stdout)
        self.assertEqual(raw["thread_id"], child)
        self.assertEqual(raw["deep_link"], "t3cork://app/environment-a/" + quote(child, safe=""))

    def test_v2_messages_and_native_session(self):
        self.make_v2_store(self.db.parent)
        link = "t3cork://app/environment-a/thread-b"
        record = json.loads(self.run_reader("resolve", "--link", link).stdout)
        self.assertEqual(record["native_session_id"], "native-codex-b")
        self.assertEqual(record["provider_instance_id"], "account-b")
        self.assertEqual(record["message_counts_by_role"], {"assistant": 2, "user": 3, "reasoning": 2})
        output = self.run_reader("show", "--link", link).stdout
        self.assertLess(output.index("user: Plan the release."), output.index("assistant: Release plan drafted."))
        self.assertNotIn("Partial stream", output)
        self.assertNotIn("Thinking about the release.", output)
        self.assertIn("user (sent by agent): Delegated task finished.", output)
        self.assertEqual(output.count("user: Plan the release."), 1)
        self.assertIn("assistant: Legacy reply not yet imported.", output)
        self.assertNotIn("Legacy reasoning.", output)
        with_reasoning = self.run_reader("show", "--link", link, "--include-reasoning").stdout
        self.assertLess(with_reasoning.index("user: Plan the release."), with_reasoning.index("reasoning: Thinking about the release."))
        self.assertLess(with_reasoning.index("reasoning: Thinking"), with_reasoning.index("assistant: Release plan drafted."))
        self.assertIn("reasoning: Legacy reasoning.", with_reasoning)
        fork = self.run_reader("show", "--link", "t3cork://app/environment-a/thread-fork").stdout
        self.assertIn("Forked from thread thread-b", fork)
        side = self.run_reader("show", "--link", "t3cork://app/environment-a/thread-side").stdout
        self.assertIn("Forked from thread thread-b", side)
        self.assertIn("Legacy note with a file.\n[attachments; metadata in projection_thread_messages.attachments_json]", output)
        latest = self.run_reader("show", "--link", link, "--limit", "1").stdout
        self.assertIn("Delegated task finished.", latest)
        self.assertNotIn("user: Plan the release.", latest)
        self.assertIn("orchestration_v2_projection_messages.payload_json", output)

    def test_link_resolves_claude_session_in_archived_thread(self):
        record = json.loads(self.run_reader("resolve", "--link", self.link).stdout)
        self.assertEqual(record["db"], str(self.db))
        self.assertEqual(record["title"], "Find the missing event")
        self.assertEqual(record["native_session_id"], "native-claude-a")
        self.assertEqual(record["message_counts_by_role"], {"assistant": 1, "reasoning": 1, "user": 1})
        self.assertEqual(record["provider_instance_id"], "account-a")

    def test_visible_messages_are_ordered_and_reasoning_is_optional(self):
        output = self.run_reader("show", "--link", self.link).stdout
        self.assertLess(output.index("user: Find"), output.index("assistant: Found"))
        self.assertNotIn("Separate reasoning", output)
        self.assertIn("[attachments;", output)
        expanded = self.run_reader("show", "--link", self.link, "--include-reasoning").stdout
        self.assertIn("reasoning: Separate reasoning", expanded)
        latest = self.run_reader("show", "--link", self.link, "--limit", "1").stdout
        self.assertIn("assistant: Found", latest)
        self.assertNotIn("user: Find", latest)

    def test_wrong_environment_never_reads_matching_thread_id(self):
        result = self.run_reader("show", "--link", "t3cork://app/wrong-environment/thread-a", "--db", str(self.db), ok=False)
        self.assertIn("not found in environment wrong-environment", result.stderr)
        self.assertNotIn("Find the event", result.stdout)

    def test_custom_dev_store_and_codex_native_session(self):
        path = self.make_store(self.home / "custom/dev", "environment-b", "codex")
        self.env["T3CODE_HOME"] = str(self.home / "custom")
        link = "t3cork-dev://app/environment-b/thread-a"
        record = json.loads(self.run_reader("resolve", "--link", link).stdout)
        self.assertEqual(record["db"], str(path))
        self.assertEqual(record["native_session_id"], "native-codex-a")

    def test_custom_home_and_explicit_thread_without_environment_file(self):
        record = json.loads(self.run_reader("resolve", "--link", self.link, "--t3-home", str(self.home / ".t3-fork")).stdout)
        self.assertEqual(record["thread_id"], "thread-a")
        self.db.with_name("environment-id").unlink()
        self.run_reader("resolve", "--link", self.link, "--db", str(self.db), ok=False)
        record = json.loads(self.run_reader("resolve", "--thread", "thread-a", "--db", str(self.db)).stdout)
        self.assertIsNone(record["environment_id"])
        self.assertIn("assistant: Found", self.run_reader("show", "--thread", "thread-a", "--db", str(self.db)).stdout)

    def test_duplicate_stores_require_selection(self):
        self.make_store(self.home / ".t3/userdata")
        result = self.run_reader("resolve", "--link", self.link, ok=False)
        self.assertIn("multiple databases", result.stderr)
        self.run_reader("resolve", "--link", self.link, "--db", str(self.db))

    def test_inventory_and_source_filtered_subjects(self):
        rows = [json.loads(line) for line in self.run_reader("inventory").stdout.splitlines()]
        self.assertEqual(rows[0]["source"], "t3-code")
        self.assertEqual(rows[0]["deep_link"], self.link)
        subjects = self.run_reader("subjects", "--source", "t3-code", "--limit", "1").stdout
        self.assertIn("Find the missing event", subjects)
        self.assertIn(self.link, subjects)
        self.assertIn("## T3 Code", self.run_reader("subjects", "--limit", "1").stdout)

    def test_missing_and_invalid_links_fail_without_creating_stores(self):
        for link in ("t3cork://app/new?projectId=p", "t3cork://app/environment-a/thread%2Fbad", "https://app/environment-a/thread-a", "t3cork://app/environment-a/x%27%20OR%201=1", "t3cork://app/environment-a/missing"):
            with self.subTest(link=link):
                self.run_reader("resolve", "--link", link, ok=False)
        missing = self.home / "missing.sqlite"
        self.run_reader("resolve", "--link", self.link, "--db", str(missing), ok=False)
        self.assertFalse(missing.exists())
        self.run_reader("show", "--link", self.link, "--limit", "0", ok=False)

    def test_reads_live_wal_and_database_connection_rejects_writes(self):
        writer = sqlite3.connect(self.db)
        self.addCleanup(writer.close)
        writer.execute("PRAGMA journal_mode=WAL")
        writer.execute("INSERT INTO projection_thread_messages VALUES ('4', 'thread-a', 'user', 'Latest WAL message.', '2026-10-04', '[]')")
        writer.commit()
        self.assertTrue(self.db.with_name("state.sqlite-wal").is_file())
        output = self.run_reader("show", "--link", self.link, "--limit", "1").stdout
        self.assertIn("Latest WAL message", output)
        before = self.db.read_bytes()
        reader = t3.open_database(self.db)
        try:
            with self.assertRaises(sqlite3.OperationalError):
                reader.execute("DELETE FROM projection_threads")
        finally:
            reader.close()
        self.assertEqual(self.db.read_bytes(), before)

    def test_existing_jsonl_and_vscode_commands_still_work(self):
        transcript = self.home / "session.jsonl"
        transcript.write_text(json.dumps({"type": "response_item", "payload": {"role": "user", "content": [{"text": "Existing Codex message"}]}}) + "\n")
        self.assertIn("user: Existing Codex message", self.run_reader("show", "--path", str(transcript)).stdout)
        vscode = self.home / "state.vscdb"
        with closing(sqlite3.connect(vscode)) as db:
            db.execute("CREATE TABLE ItemTable (key TEXT, value TEXT)")
            db.execute("INSERT INTO ItemTable VALUES (?, ?)", ("memento/interactive-session", json.dumps({"history": {"copilot": [{"text": "Existing Copilot message"}]}})))
            db.commit()
        self.assertIn("copilot: Existing Copilot message", self.run_reader("show", "--db", str(vscode)).stdout)


if __name__ == "__main__":
    unittest.main()
