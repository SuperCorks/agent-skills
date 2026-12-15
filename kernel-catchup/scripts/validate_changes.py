#!/usr/bin/env python3
"""Validate a kernel-catchup changes.json before it is shown or applied.

Usage: python3 validate_changes.py <changes.json> [--approved N1,S2,...]

Prints {ok, errors, warnings, counts, applyOrder, notApplied} and trackLayers for track edits.
Exits 1 when there are errors, 2 on unreadable input. Offline; reads nothing else.

The validator allowlists the fields of each item type, so a field Kernel adds later is refused
until this file learns it.
"""

import argparse
import json
import re
import sys
from graphlib import CycleError, TopologicalSorter

PREFIX = {
    "create_task": "N",
    "update_task": "U",
    "card": "S",
    "lifecycle": "L",
    "track_edit": "T",
    "page_edit": "O",
    "people_edit": "O",
    "event_note": "O",
    "other_action": "X",
    "draft": "D",
}

COMMON_KEYS = {
    "id", "type", "title", "evidence", "dependsOn", "note",
    "userNamedFields", "userWords", "userInstruction",
}
ITEM_KEYS = {
    "create_task": {"draft", "fromCard", "projectOrganizationId"},
    "update_task": {"taskId", "taskVersion", "taskOrganizationId", "patch", "comment",
                    "workNote", "links", "projectOrganizationId"},
    "card": {"cardId", "cardVersion", "cardKind", "provider", "cardOrganizationId",
             "matchEvidence", "action", "lifecycle", "blockedReason", "draftOverrides",
             "newTaskItem", "guestsShown", "reviewedEventOptions", "existingTaskId",
             "existingTaskVersion", "existingTaskOrganizationId", "existingTaskLifecycle",
             "attachComment", "applyFields", "completeTask", "cardTargetAction",
             "mergeCards", "reason", "noteText", "reasonText", "syncProjectGid",
             "trackingEnabled", "asanaSyncRequested", "attachmentsShown", "cardTargetTaskId",
             "eventChange", "linearBacklinkApproved", "projectOrganizationId",
             "descriptionShown", "eventOwnership"},
    "lifecycle": {"taskId", "taskVersion", "taskOrganizationId", "from", "to", "basis",
                  "blockedReason", "blockerCleared", "reverseAutoCompletion",
                  "expectedCompletedAt", "blockedByAgent", "priorLifecycle", "syncsTo",
                  "droppedReason"},
    "track_edit": {"trackId", "trackVersion", "previousTaskIds", "name", "taskIds",
                   "taskOrganizationIds", "edges", "inherited"},
    "page_edit": {"target", "targetId", "targetOrganizationId", "tab", "documentId",
                  "version", "newTabRequested", "change", "content"},
    "people_edit": {"personId", "personVersion", "createPerson", "patch", "membership",
                    "membershipUpdate", "personOrganizationIds"},
    "event_note": {"eventId", "notesVersion", "content", "eventMatchEvidence", "eventStartsAt"},
    "other_action": {"owner", "action"},
    "draft": {"channel", "destinationLink", "destinationDescription", "placement",
              "recipients", "body"},
}
OUTBOUND_KEYS = {"send", "sendNow", "notifyGuests", "postComment", "postReply"}
STRING_FIELDS = {"type", "action", "cardKind", "provider", "reason", "from", "to", "basis",
                 "target", "tab", "channel", "placement", "existingTaskLifecycle",
                 "cardTargetAction", "cardTargetTaskId", "cardId", "existingTaskId", "taskId",
                 "newTaskItem", "fromCard", "eventChange", "priorLifecycle", "lifecycle",
                 "targetId", "documentId", "eventId", "personId", "userInstruction",
                 "userWords", "descriptionShown", "eventMatchEvidence", "trackId", "name"}
PERSON_PATCH_KEYS = {"contactMethods", "emails", "familiarity", "name", "notes", "phones",
                     "slackAccounts", "timezone", "worksAt"}
PERSON_CREATE_KEYS = PERSON_PATCH_KEYS | {"memberships"}
MEMBERSHIP_UPDATE_KEYS = {"membershipId", "membershipVersion", "membershipOrganizationId",
                          "role", "endedOn"}
MEMBERSHIP_KEYS = {"organizationId", "projectId", "role", "endedOn", "projectOrganizationId"}
CARD_BASE_KEYS = {"cardId", "cardVersion", "cardKind", "provider", "cardOrganizationId",
                  "matchEvidence", "action"}
SYNC_KEYS = {"syncProjectGid", "trackingEnabled", "asanaSyncRequested", "linearBacklinkApproved",
             "attachmentsShown"}
EVENT_VIEW_KEYS = {"guestsShown", "reviewedEventOptions", "eventChange", "descriptionShown",
                   "eventOwnership"}
CARD_ACTION_KEYS = {
    ("task", "accept_new"): {"lifecycle", "blockedReason", "draftOverrides", "newTaskItem",
                             "projectOrganizationId"} | SYNC_KEYS,
    ("calendar_event", "accept_new"): EVENT_VIEW_KEYS,
    ("task", "attach"): {"existingTaskId", "existingTaskVersion", "existingTaskOrganizationId",
                         "existingTaskLifecycle", "attachComment", "applyFields", "completeTask",
                         "cardTargetAction", "cardTargetTaskId"} | SYNC_KEYS,
    ("task", "merge"): {"mergeCards"},
    ("calendar_event", "discard"): EVENT_VIEW_KEYS,
    ("calendar_event", "reject"): {"reason", "noteText"} | EVENT_VIEW_KEYS,
    ("calendar_event", "leave_pending"): {"reasonText"} | EVENT_VIEW_KEYS,
    ("*", "discard"): set(),
    ("*", "reject"): {"reason", "noteText"},
    ("*", "leave_pending"): {"reasonText", "cardTargetAction", "cardTargetTaskId"},
}
EVENT_OWNERSHIP = {"kernel", "provider"}
STRING_LIST_FIELDS = {"dependsOn", "userNamedFields", "applyFields", "guestsShown",
                      "personOrganizationIds", "taskIds", "previousTaskIds"}
EVENT_CHANGES = {"time", "hold", "cancel"}
ASANA_LISTING_SOURCE = "Kernel Asana suggestions"
# Every run reads the local agent thread stores; each one reports its own status.
THREAD_SOURCES = ("Local agent threads: T3", "Local agent threads: Codex",
                  "Local agent threads: Claude")
SOURCE_STATUSES = {"read", "partial", "not applicable", "failed"}
EVENT_CHANGE_WORDS = {"time": ("move", "time", "reschedul"), "hold": ("hold", "tentative"),
                      "cancel": ("cancel", "delete", "call off")}

# Task API (POST /tasks, PATCH /tasks/{id}) fields a catch-up may write.
CREATE_TASK_KEYS = {"title", "notes", "organizationId", "projectId", "lifecycle",
                    "blockedReason", "endDate", "startAfter", "estimateMinutes", "priority",
                    "personIds", "tagIds", "dependencyIds"}
UPDATE_TASK_KEYS = {"title", "notes", "projectId", "blockedReason", "endDate", "startAfter",
                    "estimateMinutes", "durationEstimateId", "priority", "personIds", "tagIds",
                    "dependencyIds"}
# Card draft fields (TaskSuggestionDraft) a catch-up may override.
DRAFT_OVERRIDE_KEYS = {"title", "notes", "organizationId", "projectId", "priority", "dueDate",
                       "estimateMinutes", "links"}
# Fields that change only when the user names them, in their own words.
GATED_FIELDS = {"estimateMinutes", "durationEstimateId", "dueDate", "endDate", "startAfter",
                "priority"}
APPLY_FIELDS = {"estimateMinutes", "dueDate", "priority"}

CARD_KINDS = {"task", "calendar_event", "reply"}
CARD_ACTIONS = {"accept_new", "attach", "merge", "discard", "reject", "leave_pending"}
CONSUMING_ACTIONS = {"accept_new", "attach", "discard", "reject", "leave_pending"}
PROVIDERS = {"gmail", "slack", "fireflies", "sembly", "github", "asana", "linear", "capture",
             "other"}
ACCEPT_LIFECYCLES = {"backlog", "ready", "active", "blocked"}
OPEN_LIFECYCLES = {"backlog", "ready", "active", "in_review", "blocked"}
LIFECYCLES = OPEN_LIFECYCLES | {"done", "dropped"}
REJECT_REASONS = {
    "not_mine", "not_actionable", "too_immediate", "duplicate",
    "already_done", "no_longer_needed", "noise", "other",
}
DRAFT_CHANNELS = {
    "slack", "email", "asana", "linear", "github", "kernel_reply_card",
    "report_feedback", "client_note", "other",
}
PHASE = {
    "merge": 10,
    "accept_new": 20, "attach": 20, "discard": 20, "reject": 20,
    "create_task": 30,
    "update_task": 40,
    "lifecycle": 50,
    "track_edit": 55,
    "page_edit": 60, "people_edit": 60,
    "event_note": 70,
}


def phase_of(item):
    if not isinstance(item, dict):
        return None
    kind, action = item.get("type"), item.get("action")
    if not isinstance(kind, str) or not isinstance(action, (str, type(None))):
        return None
    if kind == "card":
        return PHASE.get(action)
    if item.get("type") == "create_task" and item.get("fromCard"):
        return None  # created by the card acceptance
    return PHASE.get(item.get("type"))


def has_text(value):
    """A non-blank string, or a list holding at least one."""
    values = value if isinstance(value, list) else [value]
    return any(nonempty_str(v) for v in values)


def is_version(value, minimum=1):
    return isinstance(value, int) and not isinstance(value, bool) and value >= minimum


def nonempty_str(value):
    return isinstance(value, str) and bool(value.strip())


class Checker:
    def __init__(self, doc, approved=None):
        self.doc = doc
        self.errors = []
        self.warnings = []
        self.approved = approved
        self.org_id = None
        self.items = []
        self.valid = []  # items that passed the common checks
        self.by_id = {}
        self.track_layers = {}
        self.track_targets = {}
        self.checkers = {
            "create_task": self.check_create_task,
            "update_task": self.check_update_task,
            "card": self.check_card,
            "lifecycle": self.check_lifecycle,
            "track_edit": self.check_track_edit,
            "page_edit": self.check_page_edit,
            "people_edit": self.check_people_edit,
            "event_note": self.check_event_note,
            "other_action": self.check_other_action,
            "draft": self.check_draft,
        }

    def err(self, item_id, message):
        self.errors.append({"item": item_id, "message": message})

    def warn(self, item_id, message):
        self.warnings.append({"item": item_id, "message": message})

    # ---- shared helpers -------------------------------------------------

    def same_org(self, item, key, value=None):
        value = item.get(key) if value is None else value
        if value != self.org_id:
            self.err(item.get("id"), f"{key} {value!r} is not this run's organization; "
                                     "one organization per run")

    def gated(self, item, fields, restricted=GATED_FIELDS):
        """Gated fields need userNamedFields naming them and the user's words."""
        hit = sorted(set(fields) & restricted)
        if not hit:
            return
        named = item.get("userNamedFields") or []
        if not isinstance(named, list):
            self.err(item["id"], "userNamedFields is a list")
            named = []
        for field in hit:
            if field not in named:
                self.err(item["id"], f"{field} changes only when the user names it; add it to "
                                     "userNamedFields with their words in userWords, or drop it")
        if any(field in named for field in hit) and not nonempty_str(item.get("userWords")):
            self.err(item["id"], "userWords (the user's own words naming the change) is required")

    def allowed_keys(self, item, mapping, allowed, label):
        if not isinstance(mapping, dict):
            self.err(item["id"], f"{label} is an object")
            return False
        unknown = sorted(set(mapping) - allowed)
        if unknown:
            self.err(item["id"], f"{label} has fields this skill does not write: {unknown}")
        return True

    # ---- driver -----------------------------------------------------------

    def run(self):
        if not isinstance(self.doc, dict):
            self.err(None, "changes.json is a JSON object")
            return self.result()
        version = self.doc.get("schemaVersion")
        if isinstance(version, bool) or version != 1:
            self.err(None, "schemaVersion must be 1")
        org = self.doc.get("organization")
        self.org_id = org.get("id") if isinstance(org, dict) else None
        if not nonempty_str(self.org_id):
            self.err(None, "organization.id is required")
        items = self.doc.get("items")
        if not isinstance(items, list):
            self.err(None, "items must be a list (it may be empty)")
            return self.result()
        if not isinstance(self.doc.get("sources"), list):
            self.err(None, "sources must list every source with its status")
        else:
            self.check_thread_sources()
        self.items = items

        for index, item in enumerate(items):
            if self.check_common(index, item):
                self.valid.append(item)
        for item in self.valid:
            self.checkers[item["type"]](item)
        self.check_card_usage()
        self.check_lifecycle_conflicts()
        self.check_new_task_links()
        self.check_approval_units()
        order = self.apply_order()
        self.check_unknown_approvals()
        return self.result(order)

    def check_common(self, index, item):
        if not isinstance(item, dict):
            self.err(f"#{index}", "each item is a JSON object")
            return False
        item_id = item.get("id")
        if not isinstance(item_id, str) or not re.fullmatch(r"[A-Z]\d+", item_id):
            self.err(item_id if isinstance(item_id, str) else f"#{index}",
                     "id must look like N1, U3, S7")
            return False
        if item_id in self.by_id:
            self.err(item_id, "duplicate id")
            return False
        self.by_id[item_id] = item
        for key in sorted(STRING_FIELDS & set(item)):
            if item[key] is not None and not isinstance(item[key], str):
                self.err(item_id, f"{key} is a string")
                return False
        for key in sorted(STRING_LIST_FIELDS & set(item)):
            value = item[key]
            if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
                self.err(item_id, f"{key} is a list of strings")
                return False
        kind = item.get("type")
        if kind not in PREFIX:
            self.err(item_id, f"unknown type {kind!r}")
            return False
        if item_id[0] != PREFIX[kind]:
            self.err(item_id, f"type {kind} uses the {PREFIX[kind]} prefix")
            return False
        ok = True
        for key in sorted(OUTBOUND_KEYS & set(item)):
            self.err(item_id, f"{key} is outbound; this skill never sends")
            ok = False
        if "reopen" in item:
            self.err(item_id, "reopen is never set by a catch-up; propose an L item instead")
            ok = False
        if "startTask" in item:
            self.err(item_id, "startTask starts a timer; a catch-up never starts one")
            ok = False
        unknown = sorted(set(item) - COMMON_KEYS - ITEM_KEYS[kind] - OUTBOUND_KEYS
                         - {"reopen", "startTask"})
        if unknown:
            self.err(item_id, f"unknown fields for {kind}: {unknown}")
            ok = False
        if not nonempty_str(item.get("title")):
            self.err(item_id, "title (the line the user reads) is required")
            ok = False
        evidence = item.get("evidence")
        if isinstance(evidence, str):
            evidence = [evidence]
        if kind != "draft" and not (isinstance(evidence, list)
                                    and any(nonempty_str(e) for e in evidence)):
            self.err(item_id, "evidence (link or timestamped source) is required")
            ok = False
        return ok

    # ---- per type ---------------------------------------------------------

    def check_create_task(self, item):
        draft = item.get("draft")
        if not self.allowed_keys(item, draft, CREATE_TASK_KEYS | {"dueDate"}, "draft"):
            return
        if "dueDate" in draft:
            self.err(item["id"], "POST /tasks has no dueDate; use endDate (and startAfter)")
        if not nonempty_str(draft.get("title")):
            self.err(item["id"], "draft.title is required")
        if item.get("fromCard"):
            # The card acceptance creates this task; its fields live on the S item.
            if item.get("dependsOn"):
                self.err(item["id"], f"put dependsOn on {item['fromCard']}, which creates this task")
            if set(draft) - {"title"}:
                self.err(item["id"], "a task a card creates carries only draft.title; put its "
                                     "fields on the S item")
            return
        self.same_org(item, "draft.organizationId", draft.get("organizationId"))
        self.check_project(item, draft)
        if "lifecycle" not in draft:
            self.err(item["id"], "draft.lifecycle is required: POST /tasks defaults to backlog")
        lifecycle = draft.get("lifecycle", "backlog")
        self.check_new_lifecycle(item, lifecycle, draft.get("blockedReason"))
        self.gated(item, draft.keys())

    def check_project(self, item, fields):
        """A task's organization follows its project: the project must be this organization's."""
        if "projectId" not in fields:
            return
        if fields["projectId"] is None:
            if item["type"] == "update_task":
                self.err(item["id"], "clearing projectId can clear the task's organization; "
                                     "a catch-up never does it")
            return
        if not nonempty_str(fields["projectId"]):
            self.err(item["id"], "projectId is a project id or null")
            return
        if item.get("projectOrganizationId") != self.org_id:
            self.err(item["id"], "projectId needs projectOrganizationId (the project's own "
                                 "organization, read from Kernel) equal to this run's")

    def check_new_lifecycle(self, item, lifecycle, blocked_reason):
        if not isinstance(lifecycle, str) or lifecycle not in ACCEPT_LIFECYCLES:
            self.err(item["id"], f"new tasks start as one of {sorted(ACCEPT_LIFECYCLES)}")
        if lifecycle == "active" and not nonempty_str(item.get("userInstruction")):
            self.err(item["id"], "starting a task as active needs the user's own instruction")
        if lifecycle == "blocked" and not nonempty_str(blocked_reason):
            self.err(item["id"], "a blocked task names what it waits on (blockedReason)")
        if blocked_reason and lifecycle != "blocked":
            self.err(item["id"], "blockedReason only goes with lifecycle blocked")

    def check_update_task(self, item):
        self.same_org(item, "taskOrganizationId")
        if not nonempty_str(item.get("taskId")) or not is_version(item.get("taskVersion")):
            self.err(item["id"], "taskId and taskVersion (>= 1) are required")
        patch = item.get("patch", {})
        if isinstance(patch, dict):
            if "lifecycle" in patch:
                self.err(item["id"], "lifecycle moves are their own L item")
            if "clientNote" in patch:
                self.err(item["id"], "tasks have no clientNote; clients see a Blocked task's blockedReason")
            if "organizationId" in patch:
                self.err(item["id"], "a catch-up never moves a task to another organization")
            if "dueDate" in patch:
                self.err(item["id"], "PATCH /tasks has no dueDate; use endDate (and startAfter)")
            if "version" in patch:
                self.err(item["id"], "put the version in taskVersion, not the patch")
        if not self.allowed_keys(item, patch, UPDATE_TASK_KEYS | {"lifecycle", "clientNote",
                                 "organizationId", "dueDate", "version"}, "patch"):
            return
        self.check_project(item, patch)
        self.gated(item, patch.keys())
        if not (patch or nonempty_str(item.get("comment")) or nonempty_str(item.get("workNote"))
                or item.get("links")):
            self.err(item["id"], "nothing to change")

    def check_card(self, item):
        item_id = item["id"]
        action = item.get("action")
        kind = item.get("cardKind")
        if action not in CARD_ACTIONS:
            self.err(item_id, f"card action must be one of {sorted(CARD_ACTIONS)}")
            return
        if not nonempty_str(item.get("cardId")) or not is_version(item.get("cardVersion")):
            self.err(item_id, "cardId and cardVersion (>= 1) are required")
        if kind not in CARD_KINDS:
            self.err(item_id, "cardKind must be task, calendar_event or reply")
            return
        allowed = CARD_ACTION_KEYS.get((kind, action), CARD_ACTION_KEYS.get(("*", action)))
        if allowed is not None:
            extra = sorted(set(item) - COMMON_KEYS - CARD_BASE_KEYS - allowed - OUTBOUND_KEYS
                           - {"reopen", "startTask"})
            if extra:
                self.err(item_id, f"fields {extra} do not belong on a {kind} card's {action}")
        provider = item.get("provider")
        if provider not in PROVIDERS:
            self.err(item_id, f"provider (where the card came from, whichever list returned it) "
                              f"must be one of {sorted(PROVIDERS)}")
        self.check_card_org(item, item.get("cardOrganizationId"), item.get("matchEvidence"),
                            action != "leave_pending")

        if kind == "reply" and action not in {"leave_pending", "discard", "reject"}:
            self.err(item_id, "reply cards are never accepted or sent here")
        if kind == "calendar_event":
            if action in {"attach", "merge"}:
                self.err(item_id, "event cards are only ever accepted as events")
            change = item.get("eventChange")
            if change is not None and change not in EVENT_CHANGES:
                self.err(item_id, f"eventChange is one of {sorted(EVENT_CHANGES)} for a card "
                                  "that changes an accepted event (targetCalendarEventUpdate)")
            if "eventOwnership" in item and item["eventOwnership"] not in EVENT_OWNERSHIP:
                self.err(item_id, f"eventOwnership is one of {sorted(EVENT_OWNERSHIP)}")
            if change in EVENT_CHANGES and "eventOwnership" not in item:
                self.err(item_id, "an event change shows who owns the event (eventOwnership)")
            if "reviewedEventOptions" in item and not isinstance(item["reviewedEventOptions"], bool):
                self.err(item_id, "reviewedEventOptions is true or false")
            words = (item.get("userInstruction") or "").lower()
            if action == "accept_new" and change in EVENT_CHANGES:
                if not any(re.search(r"\b" + re.escape(word), words)
                           for word in EVENT_CHANGE_WORDS[change]):
                    self.err(item_id, f"accepting this card applies a {change} change to an "
                                      "existing event; the user's instruction must name it")
            if action == "accept_new":
                guests = item.get("guestsShown")
                if not nonempty_str(item.get("userInstruction")) or not isinstance(guests, list):
                    self.err(item_id, "accepting an event card invites its guests: it needs the "
                                      "user's own instruction naming it and its guests, and the "
                                      "guest list shown (guestsShown, [] when there are none)")
                elif not re.search(rf"\b{re.escape(item_id.lower())}\b", words):
                    self.err(item_id, f"the user's instruction must name {item_id} itself")
                if change is None and not isinstance(item.get("descriptionShown"), str):
                    self.err(item_id, "Google sends the event description to every guest; show "
                                      "it and record it in descriptionShown ('' when empty)")

        if item.get("newTaskItem") is not None and not (action == "accept_new" and kind == "task"):
            self.err(item_id, "only a task card accepted as new (accept_new) creates an N item")
        if action == "accept_new" and kind == "task":
            self.check_accept_task(item)
        if action == "attach" and kind == "task":
            self.check_attach(item)
        if action == "reject":
            if item.get("reason") not in REJECT_REASONS:
                self.err(item_id, f"reject reason must be one of {sorted(REJECT_REASONS)}")
            if provider == "asana":
                self.err(item_id, "Asana cards have no reject; discard them instead")
        if action == "merge":
            self.check_merge(item)
        if action == "leave_pending" and not nonempty_str(item.get("reasonText")):
            self.warn(item_id, "say why the card stays pending")
        if action in {"accept_new", "attach"} and kind == "task":
            self.check_asana_sync(item, provider)
        if action in {"accept_new", "attach", "reject"} and kind == "task":
            if provider in {"other", "capture"} and self.asana_listing_incomplete():
                self.err(item_id, "the Asana suggestion list was not read in full, so this card "
                                  "may be an Asana card; leave it pending")
        if action in {"accept_new", "attach"} and kind == "task" and provider == "linear":
            if not (item.get("linearBacklinkApproved") is True
                    and nonempty_str(item.get("userInstruction"))):
                self.err(item_id, "accepting a Linear card can post the Kernel task link on the "
                                  "Linear issue; leave it pending unless the user approves that "
                                  "(linearBacklinkApproved with their userInstruction)")

    def check_thread_sources(self):
        statuses = {}
        for source in self.doc["sources"]:
            if isinstance(source, dict):
                name = str(source.get("name", "")).strip().lower()
                statuses[name] = str(source.get("status", "")).strip().lower().replace("_", " ")
        for name in THREAD_SOURCES:
            status = statuses.get(name.lower())
            if status is None:
                self.err(None, f"sources must include \"{name}\" (see Local agent threads in "
                               "references/sources.md); a store this machine lacks is "
                               "\"not applicable\"")
            elif status not in SOURCE_STATUSES:
                self.err(None, f"\"{name}\" status must be read, partial, not applicable or "
                               "failed")

    def asana_listing_incomplete(self):
        for source in self.doc.get("sources") or []:
            name = str(source.get("name", "")).strip().lower() if isinstance(source, dict) else ""
            status = str(source.get("status", "")).strip().lower().replace("_", " ") if name else ""
            if name == ASANA_LISTING_SOURCE.lower() and status not in {"read", "not applicable"}:
                return True
        return False

    def check_card_org(self, item, card_org, match_evidence, deciding):
        if card_org is None:
            if deciding and not has_text(match_evidence):
                self.err(item["id"], "an unrouted card needs matchEvidence (sender, person or "
                                     "channel) before it is decided")
        elif card_org != self.org_id:
            self.err(item["id"], "card is routed to another organization")

    def check_accept_task(self, item):
        item_id = item["id"]
        self.check_new_lifecycle(item, item.get("lifecycle"), item.get("blockedReason"))
        overrides = item.get("draftOverrides", {})
        if not self.allowed_keys(item, overrides, DRAFT_OVERRIDE_KEYS, "draftOverrides"):
            return
        self.check_project(item, overrides)
        if "organizationId" in overrides:
            self.same_org(item, "draftOverrides.organizationId", overrides["organizationId"])
        elif item.get("cardOrganizationId") is None:
            self.err(item_id, "an unrouted card is accepted with draftOverrides.organizationId "
                              "set to this organization")
        self.gated(item, overrides.keys())
        if not nonempty_str(item.get("newTaskItem")):
            self.err(item_id, "accept_new names the N item it creates (newTaskItem)")

    def check_attach(self, item):
        item_id = item["id"]
        self.same_org(item, "existingTaskOrganizationId")
        if not nonempty_str(item.get("existingTaskId")) or \
                not is_version(item.get("existingTaskVersion")):
            self.err(item_id, "attach needs existingTaskId and existingTaskVersion (>= 1)")
        if item.get("blockedReason"):
            self.err(item_id, "blockedReason is refused on an attach")
        if item.get("lifecycle") is not None:
            self.err(item_id, "an attach keeps the task's own lifecycle; leave lifecycle out")
        if item.get("draftOverrides"):
            self.err(item_id, "an attach writes no draft fields except applyFields")
        fields = item.get("applyFields", [])
        if not isinstance(fields, list):
            self.err(item_id, "applyFields is a list")
            fields = []
        unknown = set(fields) - APPLY_FIELDS
        if unknown:
            self.err(item_id, f"unknown applyFields {sorted(unknown)}")
        self.gated(item, fields)
        comment = item.get("attachComment")
        if not nonempty_str(comment):
            self.err(item_id, "attach needs an attachComment written in your own words")
        elif len(comment) > 2000:
            self.err(item_id, "attachComment is over 2,000 characters")
        if "completeTask" in item and item["completeTask"] is not True:
            self.err(item_id, "completeTask is either absent or exactly true")
        if item.get("completeTask") is True:
            if item.get("cardTargetAction") != "complete":
                self.err(item_id, "completeTask only answers a \"Mark done?\" card "
                                  "(cardTargetAction: complete, from targetTaskMatch.action)")
            if item.get("cardTargetTaskId") != item.get("existingTaskId"):
                self.err(item_id, "completeTask completes existingTaskId; it must be the card's "
                                  "own target task (cardTargetTaskId, from targetTask.id)")
            if item.get("existingTaskLifecycle") == "active":
                self.warn(item_id, "completing an Active task stops its running timer and "
                                   "records the time; say so on the item's line")
            if item.get("existingTaskLifecycle") not in OPEN_LIFECYCLES:
                self.err(item_id, "completeTask needs the task's current lifecycle "
                                  "(existingTaskLifecycle), and it must be open")

    def check_merge(self, item):
        item_id = item["id"]
        if item.get("cardKind") != "task":
            self.err(item_id, "only pending task cards merge")
        others = item.get("mergeCards")
        if not isinstance(others, list) or not others:
            self.err(item_id, "merge needs mergeCards [{cardId, cardVersion, cardKind, "
                              "cardOrganizationId}]")
            return
        seen = set()
        for other in others:
            if not isinstance(other, dict) or not nonempty_str(other.get("cardId")):
                self.err(item_id, "each merged card needs its cardId")
                continue
            if other["cardId"] == item.get("cardId"):
                self.err(item_id, "a card cannot merge into itself")
            if other["cardId"] in seen:
                self.err(item_id, f"{other['cardId']} is listed twice")
            seen.add(other["cardId"])
            if other.get("cardKind") != "task":
                self.err(item_id, "only pending task cards merge")
            if not is_version(other.get("cardVersion")):
                self.err(item_id, "each merged card needs its cardVersion (>= 1)")
            unknown = set(other) - {"cardId", "cardVersion", "cardKind", "cardOrganizationId",
                                    "matchEvidence"}
            if unknown:
                self.err(item_id, f"mergeCards entries have unknown fields {sorted(unknown)}")
            if "cardOrganizationId" not in other:
                self.err(item_id, "each merged card states its cardOrganizationId (null when "
                                  "unrouted, with matchEvidence)")
            else:
                self.check_card_org(item, other.get("cardOrganizationId"),
                                    other.get("matchEvidence"), True)

    def check_asana_sync(self, item, provider):
        if provider != "asana":
            return
        if item.get("asanaSyncRequested") is True:
            if not nonempty_str(item.get("userInstruction")):
                self.err(item["id"], "asanaSyncRequested needs the user's own instruction")
            return
        if "syncProjectGid" not in item or item.get("syncProjectGid") is not None:
            self.err(item["id"], "Asana cards are accepted with syncProjectGid: null unless the "
                                 "user asked for Asana sync")
        if item.get("trackingEnabled") is not False:
            self.err(item["id"], "Asana cards are accepted with trackingEnabled: false unless the "
                                 "user asked for Asana sync; it defaults to sending status "
                                 "changes to Asana")

    def check_lifecycle_conflicts(self):
        """At most one lifecycle change per task, unless each depends on the one before it."""
        by_task = {}
        for item in self.valid:
            if item["type"] == "lifecycle" and nonempty_str(item.get("taskId")):
                by_task.setdefault(item["taskId"], []).append(
                    (item, item.get("from"), item.get("to")))
            elif item["type"] == "card" and item.get("completeTask") is True \
                    and nonempty_str(item.get("existingTaskId")):
                by_task.setdefault(item["existingTaskId"], []).append(
                    (item, item.get("existingTaskLifecycle"), "done"))
        for task_id, moves in by_task.items():
            if len(moves) < 2:
                continue
            ordered = sorted(moves, key=lambda m: len(m[0].get("dependsOn") or []))
            chained = all(
                prev[0]["id"] in (nxt[0].get("dependsOn") or []) and nxt[1] == prev[2]
                for prev, nxt in zip(ordered, ordered[1:]))
            if not chained:
                ids = ", ".join(m[0]["id"] for m in moves)
                self.err(ordered[-1][0]["id"], f"{ids} all change task {task_id}'s lifecycle; "
                         "keep one, or chain them with dependsOn so each starts where the last ended")

    def check_lifecycle(self, item):
        item_id = item["id"]
        self.same_org(item, "taskOrganizationId")
        source, target = item.get("from"), item.get("to")
        basis = item.get("basis")
        if source not in LIFECYCLES or target not in LIFECYCLES:
            self.err(item_id, "from and to must be Kernel lifecycles")
            return
        if source == target:
            self.err(item_id, "from and to are the same lifecycle")
            return
        if not nonempty_str(item.get("taskId")) or not is_version(item.get("taskVersion")):
            self.err(item_id, "taskId and taskVersion (>= 1) are required")
        reversal = item.get("reverseAutoCompletion") is True
        if (reversal or "expectedCompletedAt" in item) and not (
                reversal and basis == "catchup_exception" and source == "done"
                and "expectedCompletedAt" in item):
            self.err(item_id, "reverseAutoCompletion and expectedCompletedAt go together, only on "
                              "a catchup_exception move out of done")
            return
        if item.get("blockedReason") and target != "blocked":
            self.err(item_id, "blockedReason only goes with a move into blocked")
        if item.get("droppedReason") and target != "dropped":
            self.err(item_id, "droppedReason only goes with a move into dropped")
        allowed = False
        if basis == "task_lifecycle":
            if target == "done" and source in OPEN_LIFECYCLES:
                allowed = True
            elif target == "blocked" and source in {"backlog", "ready", "active"}:
                if not nonempty_str(item.get("blockedReason")):
                    self.err(item_id, "a Blocked move names what it waits on (blockedReason)")
                    return
                allowed = True
            elif source == "blocked" and target in {"backlog", "ready", "active"} \
                    and item.get("blockedByAgent") is True:
                allowed = True
                if item.get("priorLifecycle") != target:
                    self.err(item_id, "an agent's Blocked task returns to the lifecycle it had "
                                      "before (priorLifecycle), and to must match it")
        elif basis == "catchup_exception":
            if item.get("reverseAutoCompletion") is True:
                if source == "done" and target in OPEN_LIFECYCLES:
                    allowed = True
                    if item.get("priorLifecycle") != target:
                        self.err(item_id, "the undo restores the lifecycle the task held "
                                          "(priorLifecycle); to must match it")
                    if not nonempty_str(item.get("expectedCompletedAt")):
                        self.err(item_id, "reversing an automatic completion needs "
                                          "expectedCompletedAt from GET /inbox-resolutions")
            elif target == "ready" and source in {"active", "in_review", "blocked"}:
                allowed = True
                if source == "blocked" and not nonempty_str(item.get("blockerCleared")):
                    self.err(item_id, "say what cleared the blocker (blockerCleared)")
        elif basis == "user_request":
            allowed = nonempty_str(item.get("userInstruction"))
        if not allowed:
            self.err(item_id, f"{source} -> {target} on basis {basis!r} is not allowed; see the "
                              "Kernel skill's lifecycle rules and catch-up exception")
            return
        if source == "active":
            self.warn(item_id, "leaving Active stops a running timer and records the time; "
                               "say so on the item's line")
        if item.get("syncsTo"):
            self.warn(item_id, f"this move syncs to {item['syncsTo']}; say so on the item's line")

    def check_track_edit(self, item):
        """One final ordered membership and graph per track, including inherited requirements."""
        item_id = item["id"]
        previous = item.get("previousTaskIds", [])
        if "name" in item:
            name = item["name"]
            if not nonempty_str(name) or len(name) > 80 or any(
                    key in item for key in ("trackId", "trackVersion", "previousTaskIds")):
                self.err(item_id, "a new track needs a name (1–80 characters) and no existing track fields")
                return
            target = ("new", name.strip().casefold())
        else:
            if not nonempty_str(item.get("trackId")) or not is_version(item.get("trackVersion")) \
                    or "previousTaskIds" not in item:
                self.err(item_id, "an existing track needs trackId, trackVersion and previousTaskIds")
                return
            target = ("existing", item["trackId"])
        if target in self.track_targets:
            self.err(item_id, f"combine edits to the same track in {self.track_targets[target]}")
        self.track_targets[target] = item_id

        ordered = item.get("taskIds")
        if ordered is None or len(ordered) > 500 or len(ordered) != len(set(ordered)) \
                or not all(nonempty_str(t) for t in ordered):
            self.err(item_id, "taskIds must list up to 500 distinct track members in order")
            return
        if not ordered and "name" in item:
            self.err(item_id, "a new track needs at least one task")
            return
        organizations = item.get("taskOrganizationIds")
        if not isinstance(organizations, dict):
            self.err(item_id, "taskOrganizationIds must map existing task IDs to their organizations")
            return
        # A card-backed N item is a label. Its S item is the actual writer in applyOrder.
        existing = set(previous)
        for task_id in ordered:
            if not re.fullmatch(r"N\d+", task_id):
                existing.add(task_id)
                continue
            new_task = self.by_id.get(task_id)
            if not new_task or new_task.get("type") != "create_task":
                self.err(item_id, f"{task_id} must name a proposed new task")
                continue
            writer = new_task.get("fromCard") or task_id
            if writer not in item.get("dependsOn", []):
                self.err(item_id, f"include {writer} in dependsOn to create {task_id} first")
        if set(organizations) != existing:
            self.err(item_id, "taskOrganizationIds must cover all existing tasks before and after the edit")
        for task_id, org_id in organizations.items():
            self.same_org(item, f"taskOrganizationIds[{task_id}]", org_id)

        self.check_track_graph(item, ordered)

    def check_track_graph(self, item, ordered):
        """This graph orders work. dependsOn independently orders proposal writes."""
        item_id = item["id"]
        order = {task_id: index for index, task_id in enumerate(ordered)}
        graph = TopologicalSorter()
        for member in ordered:
            graph.add(member)
        for field in ("edges", "inherited"):
            edges = item.get(field)
            if not isinstance(edges, list):
                self.err(item_id, f"{field} must be a list, even when empty")
                return
            pairs = set()
            for edge in edges:
                if not self.allowed_keys(item, edge, {"from", "to", "requires"}, field):
                    return
                start, end = edge.get("from"), edge.get("to")
                if not nonempty_str(start) or not nonempty_str(end) or \
                        start not in order or end not in order:
                    self.err(item_id, f"{field} must connect members of the proposed track")
                    return
                if edge.get("requires") not in ("build", "deployment"):
                    self.err(item_id, f"{field} requires build or deployment")
                    return
                if (start, end) in pairs:
                    self.err(item_id, f"duplicate {field} dependency {start} → {end}")
                    return
                pairs.add((start, end))
                graph.add(end, start)
        try:
            graph.prepare()
        except CycleError as error:
            self.err(item_id, "track dependency cycle: " + " → ".join(error.args[1]))
            return
        layers = []
        while graph.is_active():
            layer = sorted(graph.get_ready(), key=order.get)
            layers.append(layer)
            graph.done(*layer)
        if self.is_approved(item_id):
            self.track_layers[item_id] = layers

    def check_page_edit(self, item):
        item_id = item["id"]
        target, tab = item.get("target"), item.get("tab")
        if target == "organization":
            self.same_org(item, "targetId")
        elif target == "project":
            if not nonempty_str(item.get("targetId")):
                self.err(item_id, "a project page edit names the project (targetId)")
            self.same_org(item, "targetOrganizationId")
        else:
            self.err(item_id, "target is organization or project")
        if not nonempty_str(tab):
            self.err(item_id, "tab is required (Overview, LLM.txt, Dates, Resources, ...)")
            return
        minimum = 0 if tab == "LLM.txt" else 1
        if not is_version(item.get("version"), minimum) and not item.get("newTabRequested") is True:
            self.err(item_id, "version is required: the page's version for Overview, the "
                              "LLM.txt version for LLM.txt, or the tab's version")
        if tab not in {"Overview", "LLM.txt"} and not item.get("documentId") \
                and not item.get("newTabRequested") is True:
            self.err(item_id, "tabs are not added unless the user asks (newTabRequested)")
        if item.get("newTabRequested") is True and (tab in {"Overview", "LLM.txt"}
                                                    or item.get("documentId")):
            self.err(item_id, "newTabRequested is only for a tab that does not exist yet")
        if item.get("newTabRequested") is True and not nonempty_str(item.get("userInstruction")):
            self.err(item_id, "newTabRequested needs the user's own instruction")
        if not nonempty_str(item.get("change")):
            self.err(item_id, "change describes the exact edit")
        if not isinstance(item.get("content"), str):
            self.err(item_id, "content is the full new text the route replaces")

    def check_people_edit(self, item):
        item_id = item["id"]
        if "personId" in item and not nonempty_str(item["personId"]):
            self.err(item_id, "personId is the existing person's id")
        if not item.get("personId") and not item.get("createPerson"):
            self.err(item_id, "personId, or createPerson after a directory search")
        if item.get("personId") and not item.get("patch") and not item.get("membership") \
                and not item.get("membershipUpdate"):
            self.err(item_id, "an existing person needs a patch, a membership or a "
                              "membershipUpdate to change")
        if "membershipUpdate" in item:
            self.check_membership_update(item)
        if item.get("personId") and item.get("createPerson"):
            self.err(item_id, "personId edits an existing person; createPerson makes a new one, not both")
        if item.get("personId") and "patch" in item \
                and self.org_id not in (item.get("personOrganizationIds") or []):
            self.err(item_id, "an existing person is edited only when they belong to this "
                              "organization (personOrganizationIds, read from Kernel)")
        for org in self.organization_refs(item.get("membership")) \
                + self.organization_refs(item.get("createPerson")) \
                + self.organization_refs(item.get("patch")):
            if org != self.org_id:
                self.err(item_id, f"membership or employer {org!r} is not this run's "
                                  "organization; one organization per run")
        fields = []
        if "patch" in item:
            if self.allowed_keys(item, item["patch"], PERSON_PATCH_KEYS, "patch"):
                fields += list(item["patch"])
            if not is_version(item.get("personVersion")):
                self.err(item_id, "a person patch needs personVersion (>= 1)")
        if "createPerson" in item:
            if self.allowed_keys(item, item["createPerson"], PERSON_CREATE_KEYS, "createPerson"):
                fields += list(item["createPerson"])
                if not nonempty_str(item["createPerson"].get("name")):
                    self.err(item_id, "createPerson.name is required")
        memberships = []
        if "membership" in item:
            memberships.append(item["membership"])
        if isinstance(item.get("createPerson"), dict):
            listed = item["createPerson"].get("memberships") or []
            if isinstance(listed, list):
                memberships += listed
            else:
                self.err(item_id, "createPerson.memberships is a list")
        for membership in memberships:
            if not self.allowed_keys(item, membership, MEMBERSHIP_KEYS, "membership"):
                continue
            if nonempty_str(membership.get("organizationId")) == nonempty_str(membership.get("projectId")):
                self.err(item_id, "a membership names exactly one of organizationId and projectId")
            if membership is not item.get("membership") and "endedOn" in membership:
                self.err(item_id, "createPerson.memberships take no endedOn")
            if membership.get("projectId") and membership.get("projectOrganizationId") != self.org_id:
                self.err(item_id, "each project membership carries its own projectOrganizationId "
                                  "(read from Kernel, stripped before sending) equal to this "
                                  "run's organization")
        self.gated(item, fields, {"familiarity"})

    def check_membership_update(self, item):
        """Change a role on, or end, a membership this organization owns."""
        item_id = item["id"]
        update = item["membershipUpdate"]
        if not item.get("personId"):
            self.err(item_id, "membershipUpdate changes an existing person's membership (personId)")
        if not self.allowed_keys(item, update, MEMBERSHIP_UPDATE_KEYS, "membershipUpdate"):
            return
        if not nonempty_str(update.get("membershipId")) or not is_version(update.get("membershipVersion")):
            self.err(item_id, "membershipUpdate needs membershipId and membershipVersion (>= 1)")
        if update.get("membershipOrganizationId") != self.org_id:
            self.err(item_id, "membershipUpdate carries membershipOrganizationId (the organization "
                              "the membership's page belongs to, read from Kernel) equal to this "
                              "run's; it is stripped before sending")
        if "role" not in update and "endedOn" not in update:
            self.err(item_id, "membershipUpdate gives role, endedOn, or both")
        if "role" in update and not (isinstance(update["role"], str) and len(update["role"]) <= 300):
            self.err(item_id, "role is text of at most 300 characters")
        ended = update.get("endedOn")
        if "endedOn" in update and ended is not None and not (
                isinstance(ended, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", ended)):
            self.err(item_id, "endedOn is a YYYY-MM-DD date, or null to make the role current again")
        if "endedOn" in update and not nonempty_str(item.get("userWords")):
            self.err(item_id, "ending or restoring a membership needs the user's words "
                              "(userWords) saying the person left or came back")

    def organization_refs(self, value):
        """Every organization id named anywhere inside a people payload."""
        found = []
        if isinstance(value, dict):
            for key, inner in value.items():
                if key in {"organizationId", "worksAtOrganizationId"}:
                    found.append(inner)
                else:
                    found.extend(self.organization_refs(inner))
        elif isinstance(value, list):
            for inner in value:
                found.extend(self.organization_refs(inner))
        return found

    def check_event_note(self, item):
        if not nonempty_str(item.get("eventId")) or not is_version(item.get("notesVersion"), 0):
            self.err(item["id"], "eventId and notesVersion (>= 0) are required")
        if not nonempty_str(item.get("eventMatchEvidence")) or not nonempty_str(item.get("eventStartsAt")):
            self.err(item["id"], "a meeting note names why the event is this client's "
                                 "(eventMatchEvidence: organizer or attendees) and its eventStartsAt; "
                                 "the apply step re-checks both on the live event")
        if not isinstance(item.get("content"), str):
            self.err(item["id"], "content is the full merged memo; the PATCH replaces it")

    def check_other_action(self, item):
        if not nonempty_str(item.get("owner")):
            self.err(item["id"], "owner names who does it")

    def check_draft(self, item):
        if item.get("channel") not in DRAFT_CHANNELS:
            self.err(item["id"], f"channel must be one of {sorted(DRAFT_CHANNELS)}")
        if not (item.get("destinationLink") or item.get("destinationDescription")):
            self.err(item["id"], "a draft names where it goes (destinationLink, or a "
                                 "destinationDescription saying the link is missing)")
        if item.get("placement") not in {"thread", "new"}:
            self.err(item["id"], "placement is thread or new")
        if not nonempty_str(item.get("body")):
            self.err(item["id"], "body is required")

    # ---- cross-item -------------------------------------------------------

    def cards(self):
        return [i for i in self.valid if i["type"] == "card"]

    def check_card_usage(self):
        decided = {}
        merged_away = {}
        primaries = {}
        for item in self.cards():
            card, action = item.get("cardId"), item.get("action")
            if not nonempty_str(card):
                continue  # reported by check_card
            if action in CONSUMING_ACTIONS:
                if card in decided:
                    self.err(item["id"], f"card already decided by {decided[card]}")
                decided[card] = item["id"]
            if action == "merge":
                if card in primaries:
                    self.err(item["id"], f"card is already a merge primary in {primaries[card]}")
                primaries[card] = item["id"]
                for other in item.get("mergeCards") or []:
                    other_id = other.get("cardId") if isinstance(other, dict) else None
                    if not nonempty_str(other_id):
                        continue  # reported by check_merge
                    if other_id in merged_away:
                        self.err(item["id"], f"{other_id} is already merged away by "
                                             f"{merged_away[other_id]}")
                    merged_away[other_id] = item["id"]
        for card, merge_id in merged_away.items():
            if card in decided:
                self.err(decided[card], f"card was merged away by {merge_id}")
            if card in primaries:
                self.err(primaries[card], f"card is merged away by {merge_id}; it cannot also "
                                          "be a merge primary")
        for card, merge_id in primaries.items():
            if card not in decided:
                self.warn(merge_id, "the merged card has no deciding S item; it stays pending")
                continue
            deciding = self.by_id[decided[card]]
            if deciding.get("action") == "leave_pending":
                continue
            if merge_id not in (deciding.get("dependsOn") or []):
                self.err(deciding["id"], f"this card is the primary of merge {merge_id}; the "
                                         f"decision must dependsOn {merge_id}")

    def check_new_task_links(self):
        for item in self.cards():
            if item.get("action") != "accept_new" or item.get("cardKind") != "task":
                continue
            target = self.by_id.get(item.get("newTaskItem"))
            if not target or target.get("type") != "create_task" \
                    or target.get("fromCard") != item["id"]:
                self.err(item["id"], "newTaskItem must name an N item whose fromCard points back "
                                     "to this S item")
        for item in self.valid:
            if item["type"] != "create_task" or not item.get("fromCard"):
                continue
            card_item = self.by_id.get(item["fromCard"])
            if not card_item or card_item.get("type") != "card" \
                    or card_item.get("action") != "accept_new" \
                    or card_item.get("cardKind") != "task":
                self.err(item["id"], "fromCard must name an S item that accepts a card")
            elif card_item.get("newTaskItem") != item["id"]:
                self.err(item["id"], "the S item must point back with newTaskItem")

    def check_approval_units(self):
        if self.approved is None:
            return
        for item in self.valid:
            if item["type"] != "create_task" or not item.get("fromCard"):
                continue
            pair = {item["id"], item["fromCard"]}
            picked = pair & self.approved
            if picked and picked != pair:
                self.err(item["id"], f"{item['id']} and {item['fromCard']} are one approval: "
                                     "approve both or neither")

    def is_approved(self, item_id):
        return self.approved is None or item_id in self.approved

    def apply_order(self):
        """Phase order, then dependencies (topological), then proposal order."""
        position = {item["id"]: index for index, item in enumerate(self.valid)}
        applied = {item["id"]: item for item in self.valid
                   if phase_of(item) is not None and self.is_approved(item["id"])}
        edges = {item_id: set() for item_id in applied}
        for item_id, item in applied.items():
            for dep in item.get("dependsOn") or []:
                if dep == item_id:
                    self.err(item_id, "an item cannot depend on itself")
                elif dep not in self.by_id:
                    self.err(item_id, f"depends on unknown item {dep}")
                elif dep not in applied:
                    dep_item = self.by_id[dep]
                    if dep_item.get("type") == "create_task" and dep_item.get("fromCard"):
                        self.err(item_id, f"depends on {dep}, which {dep_item['fromCard']} "
                                          f"creates; depend on {dep_item['fromCard']} instead")
                    elif phase_of(dep_item) is None:
                        self.err(item_id, f"depends on {dep}, which is never applied")
                    else:
                        self.err(item_id, f"depends on {dep}, which is not approved")
                elif phase_of(applied[dep]) > phase_of(item):
                    self.err(item_id, f"depends on {dep}, which applies in a later phase")
                else:
                    edges[item_id].add(dep)
        order, done = [], set()
        remaining = set(applied)
        while remaining:
            ready = [i for i in remaining if edges[i] <= done]
            if not ready:
                for item_id in sorted(remaining, key=position.get):
                    self.err(item_id, "dependency cycle")
                break
            pick = min(ready, key=lambda i: (phase_of(applied[i]), position[i]))
            order.append(pick)
            done.add(pick)
            remaining.discard(pick)
        return order

    def check_unknown_approvals(self):
        if self.approved is None:
            return
        for item_id in sorted(set(self.approved) - set(self.by_id)):
            self.err(item_id, "approved id is not in the proposal")

    def result(self, order=None):
        counts = {}
        for item in self.valid:
            prefix = item["id"][0]
            counts[prefix] = counts.get(prefix, 0) + 1
        order = order or []
        return {
            "ok": not self.errors,
            "errors": self.errors,
            "warnings": self.warnings,
            "counts": counts,
            "applyOrder": order,
            **({"trackLayers": self.track_layers} if self.track_layers else {}),
            "notApplied": [i["id"] for i in self.valid if i["id"] not in order],
        }


def parse_args(argv):
    parser = argparse.ArgumentParser(description="Validate a kernel-catchup changes.json.")
    parser.add_argument("changes", help="path to changes.json")
    parser.add_argument("--approved", action="append", metavar="IDS",
                        help="comma-separated approved item ids; may repeat")
    args = parser.parse_args(argv)
    approved = None
    if args.approved is not None:
        approved = {part.strip() for value in args.approved for part in value.split(",")
                    if part.strip()}
        if not approved:
            parser.error("--approved needs at least one item id")
    return args.changes, approved


def main(argv):
    path, approved = parse_args(argv)
    try:
        with open(path, encoding="utf-8") as handle:
            doc = json.load(handle)
    except (OSError, json.JSONDecodeError) as error:
        print(json.dumps({"ok": False, "errors": [{"item": None, "message": str(error)}]}))
        return 2
    result = Checker(doc, approved).run()
    print(json.dumps(result, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
