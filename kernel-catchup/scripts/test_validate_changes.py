"""Offline tests: python3 -m unittest discover -s scripts -p 'test_*.py' (from the skill directory)."""

import copy
import json
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from validate_changes import Checker  # noqa: E402

ORG = "org-1"

BASE = {
    "schemaVersion": 1,
    "organization": {"id": ORG, "name": "Northwind"},
    "sources": [{"name": "Kernel", "status": "read"},
                {"name": "Local agent threads: T3", "status": "read"},
                {"name": "Local agent threads: Codex", "status": "read"},
                {"name": "Local agent threads: Claude", "status": "not applicable"}],
    "items": [
        {"id": "S1", "type": "card", "title": "Merge", "action": "merge", "cardId": "c-1",
         "cardVersion": 2, "cardKind": "task", "provider": "slack", "cardOrganizationId": ORG,
         "mergeCards": [{"cardId": "c-2", "cardVersion": 1, "cardKind": "task",
                         "cardOrganizationId": ORG}], "evidence": ["e"]},
        {"id": "S2", "type": "card", "title": "Accept", "action": "accept_new", "dependsOn": ["S1"],
         "cardId": "c-1", "cardVersion": 3, "cardKind": "task", "provider": "slack",
         "cardOrganizationId": ORG, "lifecycle": "ready", "newTaskItem": "N1",
         "draftOverrides": {"title": "Rebuild emails"}, "evidence": ["e"]},
        {"id": "N1", "type": "create_task", "title": "Rebuild emails", "fromCard": "S2",
         "draft": {"title": "Rebuild emails"}, "evidence": ["e"]},
        {"id": "N2", "type": "create_task", "title": "Add filter",
         "draft": {"title": "Add filter", "lifecycle": "ready", "organizationId": ORG},
         "evidence": ["e"]},
        {"id": "U1", "type": "update_task", "title": "Note answer", "taskId": "t-1", "taskVersion": 4,
         "taskOrganizationId": ORG, "comment": "Dana answered.", "evidence": ["e"]},
        {"id": "L1", "type": "lifecycle", "title": "Back to ready", "taskId": "t-1", "taskVersion": 5,
         "taskOrganizationId": ORG, "from": "in_review", "to": "ready", "basis": "catchup_exception",
         "dependsOn": ["U1"], "evidence": ["e"]},
        {"id": "O1", "type": "event_note", "title": "Meeting links", "eventId": "ev-1",
         "notesVersion": 0, "content": "Recording", "eventMatchEvidence": "organizer dana@northwind.example",
         "eventStartsAt": "2026-12-07T10:00:00-05:00", "evidence": ["e"]},
        {"id": "X1", "type": "other_action", "title": "Priya sends plan", "owner": "Priya",
         "action": "Send the plan", "evidence": ["e"]},
        {"id": "D1", "type": "draft", "title": "Reply", "channel": "slack",
         "destinationLink": "https://example.slack.com/archives/C0/p1", "placement": "thread",
         "recipients": ["Dana"], "body": "Thanks"},
    ],
}


def run(doc, approved=None):
    return Checker(copy.deepcopy(doc), approved).run()


def with_item(item_id, **changes):
    doc = copy.deepcopy(BASE)
    for item in doc["items"]:
        if item["id"] == item_id:
            item.update(changes)
    return doc


def add(item):
    doc = copy.deepcopy(BASE)
    doc["items"].append(item)
    return doc


def messages(result):
    return " | ".join(e["message"] for e in result["errors"])


CARD = {"type": "card", "title": "t", "cardVersion": 1, "provider": "gmail",
        "cardOrganizationId": ORG, "evidence": ["e"]}


class ValidChanges(unittest.TestCase):
    def test_base_passes_with_phase_order(self):
        result = run(BASE)
        self.assertTrue(result["ok"], result["errors"])
        self.assertEqual(result["applyOrder"], ["S1", "S2", "N2", "U1", "L1", "O1"])
        self.assertEqual(set(result["notApplied"]), {"N1", "X1", "D1"})

    def test_approved_subset_filters_order(self):
        result = run(BASE, approved={"S1", "S2", "N1", "U1", "L1"})
        self.assertTrue(result["ok"], result["errors"])
        self.assertEqual(result["applyOrder"], ["S1", "S2", "U1", "L1"])

    def test_cli_exit_codes(self):
        script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "validate_changes.py")
        with tempfile.TemporaryDirectory() as tmp:
            good = os.path.join(tmp, "good.json")
            bad = os.path.join(tmp, "bad.json")
            with open(good, "w", encoding="utf-8") as handle:
                json.dump(BASE, handle)
            with open(bad, "w", encoding="utf-8") as handle:
                json.dump(with_item("D1", send=True), handle)
            ok = subprocess.run([sys.executable, script, good], capture_output=True, text=True)
            ko = subprocess.run([sys.executable, script, bad, "--approved", "S1,S2"],
                                capture_output=True, text=True)
        self.assertEqual(ok.returncode, 0, ok.stdout)
        self.assertEqual(ko.returncode, 1, ko.stdout)
        self.assertFalse(json.loads(ko.stdout)["ok"])


class TrackEdits(unittest.TestCase):
    TRACK = {
        "id": "T1", "type": "track_edit", "title": "Prepare checkout in parallel",
        "trackId": "checkout", "trackVersion": 6, "previousTaskIds": ["a", "b", "d"],
        "taskIds": ["a", "c", "b", "d"], "taskOrganizationIds": dict.fromkeys("abcd", ORG),
        "edges": [{"from": "a", "to": "b", "requires": "build"},
                  {"from": "b", "to": "d", "requires": "deployment"},
                  {"from": "c", "to": "d", "requires": "build"}],
        "inherited": [{"from": "a", "to": "c", "requires": "build"}],
        "evidence": ["Dec 7 call 25:17"],
    }

    def test_split_and_join_keep_track_order_within_each_layer(self):
        result = run(add(self.TRACK))
        self.assertTrue(result["ok"], result["errors"])
        self.assertEqual(result["trackLayers"], {"T1": [["a"], ["c", "b"], ["d"]]})
        self.assertEqual(result["applyOrder"][-3:], ["L1", "T1", "O1"])
        skipped = run(add(self.TRACK), {"O1"})
        self.assertNotIn("T1", skipped["applyOrder"])
        self.assertNotIn("trackLayers", skipped)

    def test_graph_cycle_including_inherited_edge_before_review_and_apply(self):
        for start, end in [("a", "a"), ("b", "a"), ("c", "a"), ("d", "a")]:
            edges = self.TRACK["edges"] + [{"from": start, "to": end, "requires": "build"}]
            for approved in (None, {"T1"}):
                result = run(add(dict(self.TRACK, edges=edges)), approved)
                self.assertIn("track dependency cycle", messages(result))
                self.assertIn(start, messages(result))

    def test_local_deployment_can_strengthen_an_inherited_build(self):
        edge = {"from": "a", "to": "c", "requires": "deployment"}
        result = run(add(dict(self.TRACK, edges=[edge])))
        self.assertTrue(result["ok"], result["errors"])
        self.assertEqual(result["trackLayers"]["T1"], [["a", "b", "d"], ["c"]])
        self.assertIn("duplicate", messages(run(add(dict(self.TRACK, edges=[edge, edge])))))

    def test_invalid_or_incomplete_graph_never_passes_as_empty(self):
        edge = self.TRACK["edges"][0]
        for bad in [None, {}, dict(edge, to="nonmember"), dict(edge, requires="done"),
                    dict(edge, **{"from": []}), dict(edge, send=True)]:
            self.assertFalse(run(add(dict(self.TRACK, edges=[bad])))["ok"], bad)
        for key in ("trackVersion", "previousTaskIds", "edges", "inherited", "taskOrganizationIds"):
            track = self.TRACK.copy()
            del track[key]
            self.assertFalse(run(add(track))["ok"], key)
        for task_ids in (None, ["a", "a"], [None]):
            self.assertFalse(run(add(dict(self.TRACK, taskIds=task_ids)))["ok"])

    def test_moving_the_final_member_keeps_the_source_track(self):
        source = dict(self.TRACK, id="T2", trackId="old", previousTaskIds=["a"],
                      taskIds=[], taskOrganizationIds={"a": ORG}, edges=[], inherited=[],
                      dependsOn=["T1"])
        doc = add(source)
        doc["items"].append(self.TRACK)
        result = run(doc)
        self.assertTrue(result["ok"], result["errors"])
        self.assertLess(result["applyOrder"].index("T1"), result["applyOrder"].index("T2"))
        self.assertEqual(result["trackLayers"]["T2"], [])
        self.assertIn("not approved", messages(run(doc, {"T2"})))

    def test_removing_a_foreign_or_unknown_task_is_still_out_of_scope(self):
        for extra in ({}, {"x": "other-org"}):
            organizations = dict(self.TRACK["taskOrganizationIds"], **extra)
            track = dict(self.TRACK, previousTaskIds=["a", "b", "x"], taskOrganizationIds=organizations)
            self.assertIn("taskOrganizationIds", messages(run(add(track))))

    def test_new_track_waits_for_both_kinds_of_task_creator(self):
        track = {"id": "T2", "type": "track_edit", "name": "Receipts", "title": "Group receipts",
                 "evidence": ["Dec 7 call 25:17"], "taskIds": ["N1", "N2"], "taskOrganizationIds": {},
                 "edges": [{"from": "N1", "to": "N2", "requires": "build"}], "inherited": [],
                 "dependsOn": ["S2", "N2"]}
        approved = {"S1", "S2", "N1", "N2", "T2"}
        result = run(add(track), approved)
        self.assertTrue(result["ok"], result["errors"])
        self.assertEqual(result["applyOrder"], ["S1", "S2", "N2", "T2"])
        self.assertIn("not approved", messages(run(add(track), approved - {"N2"})))
        self.assertIn("include S2", messages(run(add(dict(track, dependsOn=["N2"])))))
        self.assertIn("N9", messages(run(add(dict(track, taskIds=["N9"])))))

    def test_one_final_graph_per_track(self):
        doc = add(self.TRACK)
        doc["items"].append(dict(self.TRACK, id="T2"))
        self.assertIn("same track", messages(run(doc)))


class OutboundAndCards(unittest.TestCase):
    def test_draft_send_is_refused(self):
        self.assertIn("never sends", messages(run(with_item("D1", send=True))))

    def test_event_card_accept_needs_instruction_and_guests(self):
        doc = add(dict(CARD, id="S9", cardId="c-9", cardKind="calendar_event", action="accept_new"))
        self.assertIn("invites its guests", messages(run(doc)))
        doc = add(dict(CARD, id="S9", cardId="c-9", cardKind="calendar_event", action="accept_new",
                       userInstruction="accept S9 with dana", guestsShown=["dana@example.com"], descriptionShown=""))
        self.assertTrue(run(doc)["ok"], run(doc)["errors"])

    def test_reply_card_cannot_be_accepted(self):
        doc = add(dict(CARD, id="S9", cardId="c-9", cardKind="reply", action="accept_new"))
        self.assertIn("never accepted or sent", messages(run(doc)))

    def test_card_decided_twice(self):
        doc = add(dict(CARD, id="S9", cardId="c-1", cardKind="task", action="discard"))
        self.assertIn("already decided", messages(run(doc)))

    def test_merged_away_card_cannot_be_decided(self):
        doc = add(dict(CARD, id="S9", cardId="c-2", cardKind="task", action="discard"))
        self.assertIn("merged away", messages(run(doc)))

    def test_unrouted_card_needs_match_evidence(self):
        doc = add(dict(CARD, id="S9", cardId="c-9", cardKind="task", action="discard",
                       cardOrganizationId=None))
        self.assertIn("matchEvidence", messages(run(doc)))

    def test_card_from_other_org(self):
        doc = add(dict(CARD, id="S9", cardId="c-9", cardKind="task", action="discard",
                       cardOrganizationId="org-2"))
        self.assertIn("another organization", messages(run(doc)))

    def test_reject_needs_known_reason(self):
        doc = add(dict(CARD, id="S9", cardId="c-9", cardKind="task", action="reject", reason="meh"))
        self.assertIn("reject reason", messages(run(doc)))

    def test_asana_accept_must_turn_sync_and_tracking_off(self):
        base = dict(CARD, id="S9", cardId="c-9", cardKind="task", action="discard",
                    provider="asana")
        doc = add(dict(base, action="attach", existingTaskId="t-2", existingTaskVersion=3,
                       existingTaskOrganizationId=ORG, attachComment="Scope confirmed."))
        self.assertIn("syncProjectGid: null", messages(run(doc)))
        self.assertIn("trackingEnabled: false", messages(run(doc)))
        doc["items"][-1].update(syncProjectGid=None)
        self.assertIn("trackingEnabled: false", messages(run(doc)))
        doc["items"][-1].update(trackingEnabled=False)
        self.assertTrue(run(doc)["ok"], run(doc)["errors"])

    def test_asana_card_has_no_reject(self):
        doc = add(dict(CARD, id="S9", cardId="c-9", cardKind="task", action="reject",
                       reason="noise", provider="asana"))
        self.assertIn("no reject", messages(run(doc)))

    def test_provider_is_required(self):
        doc = add(dict(CARD, id="S9", cardId="c-9", cardKind="task", action="discard",
                       provider="inbox"))
        self.assertIn("provider", messages(run(doc)))


class AttachRules(unittest.TestCase):
    ATTACH = dict(CARD, id="S9", cardId="c-9", cardKind="task", action="attach",
                  existingTaskId="t-2", existingTaskVersion=3, existingTaskOrganizationId=ORG,
                  attachComment="Client confirmed the scope on Dec 3.")

    def test_attach_passes(self):
        self.assertTrue(run(add(dict(self.ATTACH)))["ok"])

    def test_duration_needs_user_words(self):
        doc = add(dict(self.ATTACH, applyFields=["estimateMinutes"]))
        self.assertIn("estimateMinutes changes only when the user names it", messages(run(doc)))
        doc = add(dict(self.ATTACH, applyFields=["estimateMinutes"],
                       userNamedFields=["estimateMinutes"], userWords="bump it to 10h"))
        self.assertTrue(run(doc)["ok"])

    def test_reopen_is_refused(self):
        self.assertIn("reopen", messages(run(add(dict(self.ATTACH, reopen=True)))))

    def test_cross_org_attach_is_refused(self):
        doc = add(dict(self.ATTACH, existingTaskOrganizationId="org-2"))
        self.assertIn("one organization per run", messages(run(doc)))


class TaskAndLifecycleRules(unittest.TestCase):
    def test_lifecycle_inside_update_is_refused(self):
        doc = with_item("U1", patch={"lifecycle": "ready"})
        self.assertIn("their own L item", messages(run(doc)))

    def test_client_note_is_refused(self):
        doc = with_item("U1", patch={"clientNote": "Waiting on you"})
        self.assertIn("tasks have no clientNote", messages(run(doc)))

    def test_due_date_on_new_task_needs_user_words(self):
        doc = with_item("N2", draft={"title": "Add filter", "lifecycle": "ready",
                                     "organizationId": ORG, "endDate": "2026-12-11"})
        self.assertIn("endDate changes only when the user names it", messages(run(doc)))
        doc = with_item("N2", draft={"title": "Add filter", "organizationId": ORG,
                                     "dueDate": "2026-12-11"})
        self.assertIn("no dueDate", messages(run(doc)))

    def test_ready_move_needs_catchup_basis(self):
        self.assertIn("not allowed", messages(run(with_item("L1", basis="task_lifecycle"))))

    def test_dropped_needs_user_request(self):
        doc = with_item("L1", to="dropped", basis="catchup_exception")
        self.assertIn("not allowed", messages(run(doc)))
        doc = with_item("L1", to="dropped", basis="user_request", userInstruction="drop it")
        self.assertTrue(run(doc)["ok"])

    def test_blocked_move_needs_reason(self):
        doc = with_item("L1", **{"from": "active", "to": "blocked", "basis": "task_lifecycle"})
        self.assertIn("blockedReason", messages(run(doc)))

    def test_reverse_auto_completion(self):
        doc = with_item("L1", **{"from": "done", "to": "ready", "basis": "catchup_exception",
                                 "reverseAutoCompletion": True})
        self.assertIn("expectedCompletedAt", messages(run(doc)))
        doc = with_item("L1", **{"from": "done", "to": "ready", "basis": "catchup_exception",
                                 "reverseAutoCompletion": True, "priorLifecycle": "active",
                                 "expectedCompletedAt": "2026-12-04T15:00:00Z"})
        self.assertIn("priorLifecycle", messages(run(doc)))
        doc = with_item("L1", **{"from": "done", "to": "ready", "basis": "catchup_exception",
                                 "reverseAutoCompletion": True, "priorLifecycle": "ready",
                                 "expectedCompletedAt": "2026-12-04T15:00:00Z"})
        self.assertTrue(run(doc)["ok"], run(doc)["errors"])
        doc = with_item("L1", **{"from": "done", "to": "dropped", "basis": "catchup_exception",
                                 "reverseAutoCompletion": True,
                                 "expectedCompletedAt": "2026-12-04T15:00:00Z"})
        self.assertIn("not allowed", messages(run(doc)))

    def test_dependency_must_apply_first(self):
        doc = with_item("U1", dependsOn=["L1"])
        self.assertIn("later phase", messages(run(doc)))

    def test_dependency_on_unapproved_item(self):
        result = run(BASE, approved={"L1"})
        self.assertIn("not approved", messages(result))

    def test_new_tab_needs_request(self):
        doc = add({"id": "O9", "type": "page_edit", "title": "t", "target": "organization",
                   "targetId": ORG, "tab": "Sources", "version": 1, "change": "add",
                   "content": "x", "evidence": ["e"]})
        self.assertIn("tabs are not added", messages(run(doc)))


class ReviewRegressions(unittest.TestCase):
    """Cases the pass-1 review reproduced against the first validator."""

    ATTACH = dict(CARD, id="S9", cardId="c-9", cardKind="task", action="attach",
                  existingTaskId="t-2", existingTaskVersion=3, existingTaskOrganizationId=ORG,
                  attachComment="Client confirmed the scope on Dec 3.")

    def test_card_and_new_task_are_one_approval(self):
        result = run(BASE, approved={"S1", "S2", "U1"})
        self.assertIn("one approval", messages(result))
        result = run(BASE, approved={"S1", "N1", "U1"})
        self.assertIn("one approval", messages(result))

    def test_new_task_link_is_checked_both_ways(self):
        doc = with_item("N1", fromCard=None)
        self.assertIn("newTaskItem must name an N item", messages(run(doc)))

    def test_task_api_dates_are_gated_on_updates(self):
        doc = with_item("U1", patch={"endDate": "2026-12-20", "startAfter": "2026-12-10"})
        text = messages(run(doc))
        self.assertIn("endDate changes only", text)
        self.assertIn("startAfter changes only", text)

    def test_user_words_required_with_named_fields(self):
        doc = with_item("U1", patch={"priority": 4}, userNamedFields=["priority"])
        self.assertIn("userWords", messages(run(doc)))
        doc = with_item("U1", patch={"priority": 4}, userNamedFields=["priority"],
                        userWords="make it high priority")
        self.assertTrue(run(doc)["ok"], run(doc)["errors"])

    def test_unknown_fields_are_refused(self):
        self.assertIn("does not write", messages(run(with_item("U1", patch={"billable": True}))))
        self.assertIn("unknown fields", messages(run(add(dict(self.ATTACH, startTsk=True)))))
        self.assertIn("starts a timer", messages(run(add(dict(self.ATTACH, startTask=True)))))

    def test_organization_bound_everywhere(self):
        self.assertIn("another organization",
                      messages(run(with_item("U1", patch={"organizationId": "org-2"}))))
        doc = with_item("N2", draft={"title": "x", "organizationId": "org-2"})
        self.assertIn("one organization per run", messages(run(doc)))
        doc = with_item("S2", draftOverrides={"organizationId": "org-2"})
        self.assertIn("one organization per run", messages(run(doc)))
        doc = add({"id": "O9", "type": "page_edit", "title": "t", "target": "organization",
                   "targetId": "org-2", "tab": "Overview", "version": 2, "change": "c",
                   "content": "x", "evidence": ["e"]})
        self.assertIn("one organization per run", messages(run(doc)))
        doc = copy.deepcopy(BASE)
        doc["items"][0]["mergeCards"][0]["cardOrganizationId"] = "org-2"
        self.assertIn("another organization", messages(run(doc)))

    def test_unrouted_accept_sets_organization(self):
        doc = with_item("S2", cardOrganizationId=None, matchEvidence="sender dana@example.com")
        self.assertIn("unrouted card is accepted", messages(run(doc)))
        doc = with_item("S2", cardOrganizationId=None, matchEvidence="sender dana@example.com",
                        draftOverrides={"organizationId": ORG})
        self.assertTrue(run(doc)["ok"], run(doc)["errors"])

    def test_lifecycle_bypasses_are_closed(self):
        doc = with_item("L1", **{"from": "blocked", "to": "dropped", "basis": "task_lifecycle",
                                 "blockedByAgent": True})
        self.assertIn("not allowed", messages(run(doc)))
        doc = with_item("L1", **{"from": "dropped", "to": "done", "basis": "task_lifecycle"})
        self.assertIn("not allowed", messages(run(doc)))
        doc = with_item("L1", **{"from": "blocked", "to": "ready", "basis": "task_lifecycle",
                                 "blockedByAgent": True, "priorLifecycle": "active"})
        self.assertIn("priorLifecycle", messages(run(doc)))
        doc = with_item("L1", **{"from": "blocked", "to": "ready", "basis": "task_lifecycle",
                                 "blockedByAgent": True, "priorLifecycle": "ready"})
        self.assertTrue(run(doc)["ok"], run(doc)["errors"])

    def test_complete_task_needs_mark_done_card(self):
        doc = add(dict(self.ATTACH, completeTask=True))
        self.assertIn("Mark done?", messages(run(doc)))
        doc = add(dict(self.ATTACH, completeTask=True, cardTargetAction="complete",
                       existingTaskLifecycle="done"))
        self.assertIn("must be open", messages(run(doc)))
        doc = add(dict(self.ATTACH, completeTask=True, cardTargetAction="complete",
                       existingTaskLifecycle="in_review", cardTargetTaskId="t-9"))
        self.assertIn("own target task", messages(run(doc)))
        doc = add(dict(self.ATTACH, completeTask=True, cardTargetAction="complete",
                       existingTaskLifecycle="in_review", cardTargetTaskId="t-2"))
        self.assertTrue(run(doc)["ok"], run(doc)["errors"])

    def test_whitespace_attach_comment_fails(self):
        self.assertIn("attachComment", messages(run(add(dict(self.ATTACH, attachComment="  ")))))

    def test_merge_conflicts(self):
        doc = add(dict(CARD, id="S9", cardId="c-5", cardKind="task", action="merge",
                       mergeCards=[{"cardId": "c-2", "cardVersion": 1, "cardKind": "task",
                                    "cardOrganizationId": ORG}]))
        self.assertIn("already merged away", messages(run(doc)))
        doc = add(dict(CARD, id="S9", cardId="c-5", cardKind="task", action="merge",
                       mergeCards=[{"cardId": "c-5", "cardVersion": 1, "cardKind": "task",
                                    "cardOrganizationId": ORG}]))
        self.assertIn("into itself", messages(run(doc)))

    def test_empty_run_passes(self):
        doc = copy.deepcopy(BASE)
        doc["items"] = []
        result = run(doc)
        self.assertTrue(result["ok"], result["errors"])
        self.assertEqual(result["applyOrder"], [])

    def test_event_card_with_no_guests(self):
        doc = add(dict(CARD, id="S9", cardId="c-9", cardKind="calendar_event",
                       action="accept_new", userInstruction="accept S9, no guests",
                       guestsShown=[], descriptionShown=""))
        self.assertTrue(run(doc)["ok"], run(doc)["errors"])

    def test_dependencies_sort_within_a_phase(self):
        doc = copy.deepcopy(BASE)
        doc["items"].append({"id": "U2", "type": "update_task", "title": "t", "taskId": "t-2",
                             "taskVersion": 1, "taskOrganizationId": ORG, "comment": "c",
                             "evidence": ["e"]})
        doc["items"][4]["dependsOn"] = ["U2"]  # U1 depends on later-listed U2
        result = run(doc)
        self.assertTrue(result["ok"], result["errors"])
        self.assertLess(result["applyOrder"].index("U2"), result["applyOrder"].index("U1"))

    def test_self_cycle_and_unapplied_dependencies(self):
        self.assertIn("itself", messages(run(with_item("U1", dependsOn=["U1"]))))
        self.assertIn("never applied", messages(run(with_item("U1", dependsOn=["X1"]))))
        doc = copy.deepcopy(BASE)
        doc["items"].append({"id": "U2", "type": "update_task", "title": "t", "taskId": "t-2",
                             "taskVersion": 1, "taskOrganizationId": ORG, "comment": "c",
                             "dependsOn": ["U1"], "evidence": ["e"]})
        doc["items"][4]["dependsOn"] = ["U2"]
        self.assertIn("cycle", messages(run(doc)))

    def test_familiarity_needs_its_own_words(self):
        doc = add({"id": "O9", "type": "people_edit", "title": "t", "personId": "p-1",
                   "patch": {"familiarity": "close"}, "personVersion": 2,
                   "personOrganizationIds": [ORG], "userNamedFields": ["priority"],
                   "userWords": "x", "evidence": ["e"]})
        self.assertIn("familiarity", messages(run(doc)))
        doc = add({"id": "O9", "type": "people_edit", "title": "t",
                   "createPerson": {"name": "Dana", "familiarity": "close"}, "evidence": ["e"]})
        self.assertIn("familiarity", messages(run(doc)))

    def test_malformed_input_reports_instead_of_crashing(self):
        for bad in ([1, 2], {"schemaVersion": 1, "organization": {"id": ORG}, "sources": [],
                             "items": ["x", {"type": "card"}, {"id": "S1", "type": "card_usage",
                                                               "title": "t", "evidence": ["e"]}]}):
            result = run(bad)
            self.assertFalse(result["ok"])

    def test_versions_reject_bool_and_zero(self):
        self.assertIn("taskVersion", messages(run(with_item("U1", taskVersion=True))))
        self.assertIn("taskVersion", messages(run(with_item("U1", taskVersion=0))))

    def test_overview_and_llm_txt_need_version_not_document(self):
        for tab in ("Overview", "LLM.txt"):
            doc = add({"id": "O9", "type": "page_edit", "title": "t", "target": "organization",
                       "targetId": ORG, "tab": tab, "version": 3, "change": "c",
                       "content": "x", "evidence": ["e"]})
            self.assertTrue(run(doc)["ok"], run(doc)["errors"])

    def test_cli_approved_needs_a_value(self):
        script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "validate_changes.py")
        with tempfile.TemporaryDirectory() as tmp:
            good = os.path.join(tmp, "good.json")
            with open(good, "w", encoding="utf-8") as handle:
                json.dump(BASE, handle)
            bare = subprocess.run([sys.executable, script, good, "--approved"],
                                  capture_output=True, text=True)
            repeated = subprocess.run([sys.executable, script, good, "--approved", "S1,S2,N1",
                                       "--approved", "U1"], capture_output=True, text=True)
        self.assertEqual(bare.returncode, 2)
        self.assertEqual(json.loads(repeated.stdout)["applyOrder"], ["S1", "S2", "U1"])


class PassTwoRegressions(unittest.TestCase):
    """Cases the pass-2 review reproduced."""

    ATTACH = ReviewRegressions.ATTACH

    def test_project_moves_are_bound_to_the_organization(self):
        doc = with_item("U1", patch={"projectId": "p-other"})
        self.assertIn("projectOrganizationId", messages(run(doc)))
        doc = with_item("U1", patch={"projectId": "p-other"}, projectOrganizationId="org-2")
        self.assertIn("projectOrganizationId", messages(run(doc)))
        doc = with_item("U1", patch={"projectId": None})
        self.assertIn("clearing projectId", messages(run(doc)))
        doc = with_item("U1", patch={"projectId": "p-1"}, projectOrganizationId=ORG)
        self.assertTrue(run(doc)["ok"], run(doc)["errors"])
        doc = with_item("S2", draftOverrides={"projectId": "p-other"})
        self.assertIn("projectOrganizationId", messages(run(doc)))

    def test_people_memberships_are_bound(self):
        doc = add({"id": "O9", "type": "people_edit", "title": "t", "evidence": ["e"],
                   "createPerson": {"name": "Sam", "memberships": [{"organizationId": "org-2"}]}})
        self.assertIn("one organization per run", messages(run(doc)))
        doc = add({"id": "O9", "type": "people_edit", "title": "t", "evidence": ["e"],
                   "personId": "p-1", "personOrganizationIds": ["org-2"], "personVersion": 2,
                   "patch": {"notes": "x"}})
        self.assertIn("belong to this organization", messages(run(doc)))
        doc = add({"id": "O9", "type": "people_edit", "title": "t", "evidence": ["e"],
                   "personId": "p-1", "personOrganizationIds": [ORG], "personVersion": 2,
                   "patch": {"notes": "x"}})
        self.assertTrue(run(doc)["ok"], run(doc)["errors"])

    def test_event_change_must_be_named(self):
        base = dict(CARD, id="S9", cardId="c-9", cardKind="calendar_event", action="accept_new",
                    guestsShown=["dana@example.com"], descriptionShown="", eventChange="cancel", eventOwnership="kernel")
        doc = add(dict(base, userInstruction="accept S9 with dana"))
        self.assertIn("cancel", messages(run(doc)))
        doc = add(dict(base, userInstruction="accept S9: cancel the review with dana"))
        self.assertTrue(run(doc)["ok"], run(doc)["errors"])

    def test_linear_card_needs_backlink_approval(self):
        base = dict(self.ATTACH, provider="linear")
        self.assertIn("Linear issue", messages(run(add(dict(base)))))
        doc = add(dict(base, linearBacklinkApproved=True,
                       userInstruction="attach S9, the backlink is fine"))
        self.assertTrue(run(doc)["ok"], run(doc)["errors"])

    def test_merge_primary_decision_depends_on_merge(self):
        doc = with_item("S2", dependsOn=[])
        self.assertIn("must dependsOn S1", messages(run(doc)))

    def test_event_card_cannot_create_new_task(self):
        doc = add(dict(CARD, id="S9", cardId="c-9", cardKind="calendar_event",
                       action="accept_new", userInstruction="accept S9 with dana",
                       guestsShown=["dana@example.com"], descriptionShown="", newTaskItem="N9"))
        doc["items"].append({"id": "N9", "type": "create_task", "title": "t", "fromCard": "S9",
                             "draft": {"title": "t"}, "evidence": ["e"]})
        text = messages(run(doc))
        self.assertIn("only a task card", text)
        self.assertIn("fromCard must name", text)

    def test_llm_txt_can_be_created_at_version_zero(self):
        doc = add({"id": "O9", "type": "page_edit", "title": "t", "target": "organization",
                   "targetId": ORG, "tab": "LLM.txt", "version": 0, "change": "c",
                   "content": "x", "evidence": ["e"]})
        self.assertTrue(run(doc)["ok"], run(doc)["errors"])

    def test_wrong_json_types_do_not_crash(self):
        for bad in ({"type": []}, {"applyFields": [1]}, {"action": {"x": 1}}):
            item = dict(self.ATTACH, **bad)
            self.assertFalse(run(add(item))["ok"])


class PassTwoNeon(unittest.TestCase):
    ATTACH = ReviewRegressions.ATTACH

    def test_people_payloads_are_checked(self):
        doc = add({"id": "O9", "type": "people_edit", "title": "t", "evidence": ["e"],
                   "personId": "p-1", "personOrganizationIds": [ORG], "patch": {"notes": "x"}})
        self.assertIn("personVersion", messages(run(doc)))
        doc = add({"id": "O9", "type": "people_edit", "title": "t", "evidence": ["e"],
                   "personId": "p-1", "personOrganizationIds": [ORG],
                   "membership": {"organizationId": "org-2", "role": "Lead"}})
        self.assertIn("one organization per run", messages(run(doc)))
        doc = add({"id": "O9", "type": "people_edit", "title": "t", "evidence": ["e"],
                   "personId": "p-1", "personOrganizationIds": [ORG],
                   "membership": {"projectId": "p-x"}})
        self.assertIn("project membership", messages(run(doc)))
        doc = add({"id": "O9", "type": "people_edit", "title": "t", "evidence": ["e"],
                   "createPerson": "bogus"})
        self.assertFalse(run(doc)["ok"])
        doc = add({"id": "O9", "type": "people_edit", "title": "t", "evidence": ["e"],
                   "createPerson": {"name": "Sam", "familiarity": "close"},
                   "userNamedFields": "familiarity", "userWords": "x"})
        self.assertFalse(run(doc)["ok"])

    def test_card_fields_follow_the_action(self):
        doc = add(dict(CARD, id="S9", cardId="c-9", cardKind="task", action="discard",
                       completeTask=True))
        self.assertIn("do not belong", messages(run(doc)))
        doc = add(dict(CARD, id="S9", cardId="c-9", cardKind="calendar_event",
                       action="accept_new", userInstruction="accept S9 with dana",
                       guestsShown=[], draftOverrides={"organizationId": "org-2"}))
        self.assertIn("do not belong", messages(run(doc)))

    def test_completing_active_task_warns(self):
        doc = add(dict(self.ATTACH, completeTask=True, cardTargetAction="complete",
                       cardTargetTaskId="t-2", existingTaskLifecycle="active"))
        result = run(doc)
        self.assertTrue(result["ok"], result["errors"])
        self.assertIn("timer", " ".join(w["message"] for w in result["warnings"]))

    def test_unhashable_values_do_not_crash(self):
        doc = copy.deepcopy(BASE)
        doc["items"][0]["mergeCards"].append({"cardVersion": 1, "cardKind": "task",
                                              "cardOrganizationId": ORG})
        doc["items"][0]["mergeCards"].append({"cardId": ["x"], "cardVersion": 1})
        self.assertFalse(run(doc)["ok"])
        self.assertNotIn("None is already", messages(run(doc)))
        for key in ("reason", "channel", "from", "fromCard"):
            bad = copy.deepcopy(BASE)
            bad["items"][-1][key] = ["x"]
            self.assertFalse(run(bad, approved={"S1", "S2", "N1"})["ok"])

    def test_whitespace_and_bool_schema(self):
        doc = copy.deepcopy(BASE)
        doc["schemaVersion"] = True
        self.assertIn("schemaVersion", messages(run(doc)))
        self.assertIn("evidence", messages(run(with_item("U1", evidence=["   "]))))
        self.assertIn("nothing to change", messages(run(with_item("U1", comment="  "))))

    def test_dropped_reason_allowed_on_user_drop(self):
        doc = with_item("L1", to="dropped", basis="user_request", userInstruction="drop it",
                        droppedReason="client cancelled")
        self.assertTrue(run(doc)["ok"], run(doc)["errors"])

    def test_dependency_on_card_created_task_points_at_card(self):
        self.assertIn("depend on S2 instead", messages(run(with_item("U1", dependsOn=["N1"]))))


class PassTwoFable(unittest.TestCase):
    def test_plain_new_task_states_its_lifecycle(self):
        doc = with_item("N2", draft={"title": "Add filter", "organizationId": ORG})
        self.assertIn("defaults to backlog", messages(run(doc)))

    def test_card_created_task_carries_only_title(self):
        doc = with_item("N1", draft={"title": "Rebuild emails", "lifecycle": "blocked"})
        self.assertIn("only draft.title", messages(run(doc)))

    def test_attestation_flags_must_be_true(self):
        doc = add(dict(ReviewRegressions.ATTACH, provider="asana", asanaSyncRequested="no",
                       userInstruction="x"))
        self.assertIn("syncProjectGid", messages(run(doc)))

    def test_person_employer_is_bound(self):
        doc = add({"id": "O9", "type": "people_edit", "title": "t", "evidence": ["e"],
                   "personId": "p-1", "personOrganizationIds": [ORG], "personVersion": 2,
                   "patch": {"worksAt": {"organizationId": "org-2"}}})
        self.assertIn("one organization per run", messages(run(doc)))


class PassThreeRegressions(unittest.TestCase):
    ATTACH = ReviewRegressions.ATTACH
    EVENT = dict(CARD, id="S9", cardId="c-9", cardKind="calendar_event", action="accept_new",
                 guestsShown=["pat@example.com"], descriptionShown="")

    def test_event_instruction_names_this_card(self):
        doc = add(dict(self.EVENT, userInstruction="accept S7 with Pat"))
        self.assertIn("name S9 itself", messages(run(doc)))
        doc = add(dict(self.EVENT, userInstruction="accept S9 with Pat"))
        self.assertTrue(run(doc)["ok"], run(doc)["errors"])

    def test_event_description_must_be_shown(self):
        event = dict(self.EVENT, userInstruction="accept S9 with Pat")
        del event["descriptionShown"]
        self.assertIn("descriptionShown", messages(run(add(event))))

    def test_move_counts_as_time_change(self):
        doc = add(dict(self.EVENT, eventChange="time", eventOwnership="kernel", userInstruction="accept S9, move it"))
        self.assertTrue(run(doc)["ok"], run(doc)["errors"])

    def test_unknown_provider_waits_for_asana_list(self):
        doc = add(dict(self.ATTACH, provider="other"))
        doc["sources"].append({"name": "Kernel Asana suggestions", "status": "failed"})
        self.assertIn("may be an Asana card", messages(run(doc)))

    def test_reversal_fields_are_exclusive(self):
        doc = with_item("L1", **{"from": "done", "to": "dropped", "basis": "user_request",
                                 "userInstruction": "drop it", "reverseAutoCompletion": True,
                                 "priorLifecycle": "active",
                                 "expectedCompletedAt": "2026-12-04T15:00:00Z"})
        self.assertIn("go together", messages(run(doc)))

    def test_each_project_membership_carries_its_organization(self):
        doc = add({"id": "O9", "type": "people_edit", "title": "t", "evidence": ["e"],
                   "createPerson": {"name": "Sam", "memberships": [
                       {"projectId": "p-a", "projectOrganizationId": ORG},
                       {"projectId": "p-b"}]}})
        self.assertIn("its own projectOrganizationId", messages(run(doc)))

    def test_event_note_needs_match_evidence(self):
        doc = with_item("O1", eventMatchEvidence="")
        self.assertIn("eventMatchEvidence", messages(run(doc)))

    def test_card_created_task_dependencies_go_on_the_card(self):
        doc = with_item("N1", dependsOn=["O1"])
        self.assertIn("put dependsOn on S2", messages(run(doc)))

    def test_new_tab_flag_only_for_missing_tabs(self):
        doc = add({"id": "O9", "type": "page_edit", "title": "t", "target": "organization",
                   "targetId": ORG, "tab": "Overview", "newTabRequested": True,
                   "userInstruction": "add it", "change": "c", "content": "x",
                   "evidence": ["e"]})
        self.assertIn("does not exist yet", messages(run(doc)))

    def test_more_malformed_shapes(self):
        cases = [
            with_item("N2", draft={"title": "x", "organizationId": ORG, "lifecycle": ["ready"]}),
            add(dict(self.EVENT, userInstruction=["accept S9"])),
            add({"id": "O9", "type": "people_edit", "title": "t", "evidence": ["e"],
                 "personId": "p-1", "personOrganizationIds": [1]}),
            add({"id": "O9", "type": "people_edit", "title": "t", "evidence": ["e"],
                 "createPerson": {"name": "Sam", "memberships": 3}}),
        ]
        for doc in cases:
            self.assertFalse(run(doc)["ok"])


class PassThreeFable(unittest.TestCase):
    ATTACH = ReviewRegressions.ATTACH
    EVENT = PassThreeRegressions.EVENT

    def test_event_change_words_match_word_starts(self):
        doc = add(dict(self.EVENT, eventChange="hold", eventOwnership="kernel", userInstruction="accept S9 for the Household team"))
        self.assertIn("must name it", messages(run(doc)))
        doc = add(dict(self.EVENT, eventChange="hold", eventOwnership="kernel", userInstruction="accept S9 and hold it"))
        self.assertTrue(run(doc)["ok"], run(doc)["errors"])

    def test_complete_task_must_be_literal_true(self):
        doc = add(dict(self.ATTACH, completeTask=1))
        self.assertIn("exactly true", messages(run(doc)))

    def test_membership_only_for_person_outside_org(self):
        doc = add({"id": "O9", "type": "people_edit", "title": "t", "evidence": ["e"],
                   "personId": "p-1", "personOrganizationIds": [],
                   "membership": {"organizationId": ORG, "role": "Lead"}})
        self.assertTrue(run(doc)["ok"], run(doc)["errors"])
        doc = add({"id": "O9", "type": "people_edit", "title": "t", "evidence": ["e"],
                   "personId": "p-1", "personVersion": 2, "personOrganizationIds": ["org-2"],
                   "patch": {"notes": "x"}})
        self.assertIn("belong to this organization", messages(run(doc)))

    def test_membership_shapes(self):
        doc = add({"id": "O9", "type": "people_edit", "title": "t", "evidence": ["e"],
                   "personId": "p-1", "personOrganizationIds": [ORG], "membership": {"role": "Lead"}})
        self.assertIn("exactly one of organizationId and projectId", messages(run(doc)))
        doc = add({"id": "O9", "type": "people_edit", "title": "t", "evidence": ["e"],
                   "createPerson": {"name": "Sam", "memberships": [
                       {"organizationId": ORG, "endedOn": "2026-12-01"}]}})
        self.assertIn("no endedOn", messages(run(doc)))
        doc = add({"id": "O9", "type": "people_edit", "title": "t", "evidence": ["e"],
                   "personId": "p-1", "personOrganizationIds": [ORG], "createPerson": {"name": "Sam"}})
        self.assertIn("not both", messages(run(doc)))

    def test_asana_listing_source_name_and_spelling(self):
        for status in ("not applicable", "not_applicable", "read"):
            doc = add(dict(self.ATTACH, provider="other"))
            doc["sources"].append({"name": "Kernel Asana suggestions", "status": status})
            self.assertNotIn("may be an Asana card", messages(run(doc)), status)
        doc = add(dict(self.ATTACH, provider="other"))
        doc["sources"].append({"name": "Asana (client project)", "status": "failed"})
        self.assertNotIn("may be an Asana card", messages(run(doc)))

    def test_dependency_on_malformed_item_does_not_crash(self):
        doc = add({"id": "X9", "type": ["card"], "action": ["x"], "title": "t", "evidence": ["e"]})
        doc["items"][0]["dependsOn"] = ["X9"]
        result = run(doc)
        self.assertFalse(result["ok"])


class PassThreeNeon(unittest.TestCase):
    ATTACH = ReviewRegressions.ATTACH
    EVENT = PassThreeRegressions.EVENT
    LIFE = {"id": "L9", "type": "lifecycle", "title": "t", "evidence": ["e"], "taskId": "t-1",
            "taskVersion": 3, "taskOrganizationId": ORG, "from": "in_review", "to": "done",
            "basis": "task_lifecycle"}

    def test_two_lifecycle_moves_on_one_task(self):
        doc = add(self.LIFE)
        doc["items"].append(dict(self.LIFE, id="L8", to="blocked", blockedReason="x"))
        self.assertIn("lifecycle", messages(run(doc)))
        self.assertIn("chain them", messages(run(doc)))

    def test_reasons_only_with_their_lifecycle(self):
        doc = add(dict(self.LIFE, blockedReason="waiting"))
        self.assertIn("blockedReason only goes", messages(run(doc)))
        doc = add(dict(self.LIFE, droppedReason="no longer needed"))
        self.assertIn("droppedReason only goes", messages(run(doc)))

    def test_asana_listing_blocks_reject_and_ignores_case(self):
        doc = add(dict(self.ATTACH, provider="other", action="reject", reason="not_relevant",
                       noteText="x"))
        doc["items"][-1] = {k: v for k, v in doc["items"][-1].items()
                            if k in {"id", "type", "title", "evidence", "cardId", "cardVersion",
                                     "cardKind", "provider", "cardOrganizationId", "action",
                                     "reason", "noteText"}}
        doc["sources"].append({"name": "Kernel Asana suggestions", "status": "failed"})
        self.assertIn("may be an Asana card", messages(run(doc)))
        doc = add(dict(self.ATTACH, provider="other"))
        doc["sources"].append({"name": "Kernel Asana suggestions", "status": "Read"})
        self.assertNotIn("may be an Asana card", messages(run(doc)))

    def test_match_evidence_needs_text(self):
        doc = add(dict(self.ATTACH, cardOrganizationId=None, matchEvidence=["   "]))
        self.assertIn("matchEvidence", messages(run(doc)))

    def test_person_shapes(self):
        doc = add({"id": "O9", "type": "people_edit", "title": "t", "evidence": ["e"],
                   "personId": "p-1", "personOrganizationIds": [ORG]})
        self.assertIn("a patch, a membership or a membershipUpdate", messages(run(doc)))
        doc = add({"id": "O9", "type": "people_edit", "title": "t", "evidence": ["e"],
                   "personId": "p-1", "personOrganizationIds": [ORG],
                   "membership": {"organizationId": ORG, "projectId": "p-a",
                                  "projectOrganizationId": ORG}})
        self.assertIn("exactly one", messages(run(doc)))

    def test_event_fields(self):
        doc = add(dict(self.EVENT, eventChange="time", userInstruction="accept S9, move it"))
        self.assertIn("eventOwnership", messages(run(doc)))
        doc = add(dict(self.EVENT, eventChange="time", eventOwnership="bogus",
                       userInstruction="accept S9, move it"))
        self.assertIn("eventOwnership is one of", messages(run(doc)))
        doc = add(dict(self.EVENT, reviewedEventOptions="yes", userInstruction="accept S9"))
        self.assertIn("true or false", messages(run(doc)))

    def test_event_keys_refused_on_task_discard(self):
        doc = add({"id": "S9", "type": "card", "title": "t", "evidence": ["e"], "cardId": "c-9",
                   "cardVersion": 1, "cardKind": "task", "provider": "slack",
                   "cardOrganizationId": ORG, "action": "discard", "guestsShown": ["a@b.c"]})
        self.assertFalse(run(doc)["ok"])


class ThreadSources(unittest.TestCase):
    def test_each_thread_store_is_required(self):
        for name in ("T3", "Codex", "Claude"):
            doc = copy.deepcopy(BASE)
            doc["sources"] = [s for s in doc["sources"]
                              if s["name"] != f"Local agent threads: {name}"]
            self.assertIn(f"Local agent threads: {name}", messages(run(doc)))

    def test_a_vague_local_entry_does_not_count(self):
        doc = copy.deepcopy(BASE)
        doc["sources"] = [{"name": "Kernel", "status": "read"}, {"name": "Local", "status": "read"}]
        self.assertIn("Local agent threads: T3", messages(run(doc)))

    def test_thread_store_status_is_checked(self):
        doc = copy.deepcopy(BASE)
        doc["sources"][1]["status"] = "skipped"
        self.assertIn("status must be", messages(run(doc)))
        for status in ("read", "Partial", "not_applicable", "failed"):
            doc["sources"][1]["status"] = status
            self.assertNotIn("Local agent threads", messages(run(doc)))


class MembershipUpdates(unittest.TestCase):
    def item(self, update, **extra):
        base = {"id": "O9", "type": "people_edit", "title": "t", "evidence": ["e"],
                "personId": "p-1", "personOrganizationIds": [ORG],
                "membershipUpdate": dict({"membershipId": "m-1", "membershipVersion": 2,
                                          "membershipOrganizationId": ORG}, **update)}
        base.update(extra)
        return add(base)

    def test_role_change_passes(self):
        result = run(self.item({"role": "Head of Ops"}))
        self.assertTrue(result["ok"], result["errors"])

    def test_ending_needs_user_words_and_a_date(self):
        self.assertIn("userWords", messages(run(self.item({"endedOn": "2026-12-01"}))))
        result = run(self.item({"endedOn": "2026-12-01"}, userWords="Dana left last week"))
        self.assertTrue(result["ok"], result["errors"])
        self.assertIn("YYYY-MM-DD", messages(run(self.item({"endedOn": "Dec 1"}, userWords="x"))))

    def test_other_org_membership_refused(self):
        self.assertIn("membershipOrganizationId",
                      messages(run(self.item({"role": "x", "membershipOrganizationId": "org-2"}))))

    def test_needs_role_or_end_and_ids(self):
        self.assertIn("role, endedOn, or both", messages(run(self.item({}))))
        self.assertIn("membershipVersion", messages(run(self.item({"role": "x", "membershipVersion": 0}))))
        self.assertIn("does not write", messages(run(self.item({"role": "x", "restoreWorksAt": True}))))


if __name__ == "__main__":
    unittest.main()
