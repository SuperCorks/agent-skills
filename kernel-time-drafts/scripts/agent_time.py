#!/usr/bin/env python3
"""Measure T3 agent run time and add a share of it to each task's attention.

`runs` reads one environment database (read-only) and prints each thread's run intervals.
`allocate` gives every workstream minute to one task, or splits it, and applies the billing policy.
"""

import argparse
from collections import defaultdict
from datetime import datetime, timedelta, timezone
import json
import math
from pathlib import Path
import re
import sqlite3
import sys

DEFAULT_POLICY = Path('~/.agents/skills/kernel-time-drafts/billing.local.json')
# A silence longer than this inside a run counts only up to this length (overnight waits, queues).
IDLE_CAP = timedelta(minutes=15)
SCHEDULED_MESSAGE = 'scheduled-task-message:'
CHILD_KEY = re.compile(r'^\s*(?:Review(?: of)?:? |Check |Re-?check |Verify )?([A-Z][A-Z0-9]*-\d+)\b')


def parse(value):
    result = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if result.utcoffset() is None:
        raise ValueError(f'Timestamp needs an explicit offset: {value}')
    return result


def utc(value):
    return value.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3] + 'Z'


def minutes(delta):
    return delta.total_seconds() / 60


def merge(intervals):
    merged = []
    for start, end in sorted(intervals):
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return merged


def connect(path):
    """Read-only, including a stopped environment's WAL database (see t3_attention.py)."""
    uri = f'file:{Path(path).expanduser()}'
    try:
        db = sqlite3.connect(f'{uri}?mode=ro', uri=True)
        db.execute('SELECT 1 FROM sqlite_master').fetchone()
        return db
    except sqlite3.OperationalError:
        return sqlite3.connect(f'{uri}?mode=ro&immutable=1', uri=True)


def has_table(db, name):
    return db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone()


def item_marks(db, column, value):
    """Every time one run's or native child thread's items show activity."""
    return [parse(at) for row in db.execute(
        "SELECT updated_at, json_extract(payload_json, '$.startedAt'), "
        "json_extract(payload_json, '$.completedAt') "
        f'FROM orchestration_v2_projection_turn_items WHERE {column} = ?', (value,)) for at in row if at]


def active_spans(start, end, marks, window):
    """The span split at each sign of activity, with every silence capped, inside the window."""
    points = sorted({start, end} | {at for at in marks if start < at < end})
    for a, b in zip(points, points[1:]):
        a, b = max(a, window[0]), min(b, a + IDLE_CAP, window[1])
        if b > a:
            yield a, b


def collect_runs(db, window, now=None):
    now = now or datetime.now(timezone.utc)
    threads = {}
    for thread_id, title, payload in db.execute(
            'SELECT thread_id, title, payload_json FROM orchestration_v2_projection_threads'):
        payload = json.loads(payload)
        lineage = payload.get('lineage') or {}
        # A fork is its own workstream. A delegated child belongs to its parent, which can be in
        # another environment.
        parent = lineage.get('parentThreadId') if lineage.get('relationshipToParent') == 'subagent' else None
        threads[thread_id] = {'title': title,
                              'parent': parent or (payload.get('delegatedFrom') or {}).get('threadId')}
    active, excluded, attended = defaultdict(list), [], set()

    def add(thread_id, status, started, completed, marks, scheduled=False):
        if not started:  # never left the queue
            return
        activity = marks()
        spans = list(active_spans(parse(started), parse(completed) if completed else min(now, window[1]),
                                  activity, window))
        # A run that stopped early still worked until then. T3 also marks runs cut off by a restart
        # as cancelled, so only a cancelled run with no activity is left out.
        idle = status == 'cancelled' and not activity
        if spans and not idle and not scheduled:
            attended.add(thread_id)
        (excluded if idle else active[thread_id]).extend(spans)

    within = (utc(window[1]), utc(window[0]))
    for run_id, thread_id, status, completed, payload in db.execute(
            'SELECT run_id, thread_id, status, completed_at, payload_json '
            'FROM orchestration_v2_projection_runs WHERE requested_at < ? '
            'AND (completed_at IS NULL OR completed_at > ?)', within).fetchall():
        payload = json.loads(payload)
        add(thread_id, status, payload.get('startedAt'), completed,
            lambda: item_marks(db, 'run_id', run_id),
            (payload.get('userMessageId') or '').startswith(SCHEDULED_MESSAGE))
    # A provider's own subagents have no run row, and can outlast the run that started them.
    if has_table(db, 'orchestration_v2_projection_subagents'):
        for parent_id, child_id, status, started, completed in db.execute(
                'SELECT thread_id, child_thread_id, status, started_at, completed_at '
                "FROM orchestration_v2_projection_subagents WHERE origin = 'provider_native' "
                'AND child_thread_id IS NOT NULL AND started_at < ? '
                'AND (completed_at IS NULL OR completed_at > ?)', within).fetchall():
            threads.setdefault(child_id, {'title': None, 'parent': parent_id})
            add(child_id, status, started, completed, lambda: item_marks(db, 'thread_id', child_id))
    wanted = {thread_id for thread_id, spans in active.items() if spans}
    for thread_id in list(wanted):  # keep ancestors so children can be traced to their workstream
        while (thread_id := (threads.get(thread_id) or {}).get('parent')) and thread_id not in wanted:
            wanted.add(thread_id)
    return {
        'window': [utc(window[0]), utc(window[1])],
        'excludedMinutes': round(sum(minutes(b - a) for a, b in excluded), 1),
        'threads': {thread_id: {
            **threads.get(thread_id, {'title': None, 'parent': None}),
            'scheduledOnly': bool(active.get(thread_id)) and thread_id not in attended,
            'runs': [[utc(a), utc(b)] for a, b in merge(active.get(thread_id, []))],
        } for thread_id in sorted(wanted)},
    }


def load_policy(path):
    policy = json.loads(Path(path).expanduser().read_text())
    if not isinstance(policy, dict):
        raise ValueError('the policy must be a JSON object')
    share, step, floor = (policy.get(k, d) for k, d in
                          (('agentShare', None), ('roundUpMinutes', 1), ('minimumMinutes', 0)))
    if type(share) not in (int, float) or not 0 <= share <= 1:
        raise ValueError('agentShare must be a number between 0 and 1')
    if type(step) is not int or step < 1 or type(floor) is not int or floor < 0:
        raise ValueError('roundUpMinutes must be a whole number from 1, minimumMinutes from 0')
    return {'agentShare': share, 'roundUpMinutes': step, 'minimumMinutes': floor}


def billed(raw, recorded, policy):
    """Round up once per task and day. A task with recorded time only gets a top-up of 5+ min."""
    raw = round(raw, 6)
    if raw <= 0:
        return 0
    if recorded:
        return math.ceil(raw) if raw >= 5 else 0
    step = policy['roundUpMinutes']
    return max(math.ceil(raw / step) * step, policy['minimumMinutes'])


def combine(outputs):
    """Union several environments. A thread moved between them appears once."""
    if len({tuple(output['window']) for output in outputs}) != 1:
        raise ValueError('Every runs file must cover the same window')
    threads = {}
    for output in outputs:
        for thread_id, thread in output['threads'].items():
            known = threads.setdefault(thread_id, {'title': None, 'parent': None, 'scheduledOnly': True, 'runs': []})
            known['title'] = known['title'] or thread['title']
            known['parent'] = known['parent'] or thread['parent']
            if thread['runs'] and not thread.get('scheduledOnly'):
                known['scheduledOnly'] = False
            known['runs'] = merge(known['runs'] + [[parse(a), parse(b)] for a, b in thread['runs']])
    return threads


def allocate(outputs, plan, policy):
    threads, tasks = combine(outputs), {}
    claims = defaultdict(list)  # thread -> [(ref, from, to)]
    keys = defaultdict(list)
    for task in plan['tasks']:
        ref = task['ref']
        if ref in tasks:
            raise ValueError(f'Duplicate task ref: {ref}')
        if task.get('attentionMinutes', 0) < 0:
            raise ValueError(f'Negative attention: {ref}')
        covered = [[parse(a), parse(b)] for a, b in task.get('recorded', []) + task.get('drafted', [])]
        tasks[ref] = {**task, 'covered': covered}
        keys[task.get('key')].append(ref)
        for link in task.get('threads', []):
            link = {'threadId': link} if isinstance(link, str) else link
            claims[link['threadId']].append((
                ref, parse(link['from']) if link.get('from') else None,
                parse(link['to']) if link.get('to') else None))
    ignored = set(plan.get('ignoreThreads', []))

    def ancestry(thread_id):
        chain = [thread_id]
        while (parent := (threads.get(chain[-1]) or {}).get('parent')) and parent not in chain:
            chain.append(parent)
        return chain

    def owners(chain, a, b):
        """The tasks a thread works on from a to b, from its nearest link, and whether that link is
        its own rather than the whole workstream's. None when ignored, empty when unmapped."""
        for depth, thread_id in enumerate(chain):
            refs = {ref for ref, since, until in claims.get(thread_id, [])
                    if (not since or since <= a) and (not until or until >= b)}
            top = thread_id == chain[-1]
            # A title only suggests a task: an explicit link or an ignored workstream overrules it.
            if not refs and not top and thread_id not in claims and not ignored & set(chain[depth:]):
                key = CHILD_KEY.match((threads.get(thread_id) or {}).get('title') or '')
                named = keys.get(key.group(1), []) if key else []
                refs = set(named) if len(named) == 1 else set()
            if refs:
                return refs, not top
            if thread_id in ignored:
                return None, False
            if thread_id in claims:  # linked, but not at this time
                return set(), False
        return set(), False

    workstreams = defaultdict(list)
    for thread_id, thread in threads.items():
        chain = ancestry(thread_id)
        workstreams[chain[-1]] += [(a, b, chain) for a, b in thread['runs']]

    agent, streams, unmapped = defaultdict(float), {}, {}
    for root, runs in workstreams.items():
        points = {p for a, b, _ in runs for p in (a, b)}
        points |= {p for _, _, chain in runs for t in chain for _, *ends in claims.get(t, []) for p in ends if p}
        points |= {p for task in tasks.values() for span in task['covered'] for p in span}
        points, total, missed = sorted(points), 0.0, 0.0
        for a, b in zip(points, points[1:]):
            live = [owners(chain, a, b) for start, end, chain in runs if start <= a and end >= b]
            live = [(refs, own) for refs, own in live if refs is not None]
            if not live:
                continue
            found = [(refs, own) for refs, own in live if refs]
            if not found:
                missed += minutes(b - a)
                continue
            # A child working on its own task outranks the parent waiting on it. That still holds
            # when the child's time is already billed: the minute never falls back to the parent.
            found = [item for item in found if item[1]] or found
            billed_already = {ref for refs, _ in found
                              if any(start <= a and end >= b for t in refs for start, end in tasks[t]['covered'])
                              for ref in refs}
            refs = set().union(*(refs for refs, _ in found))
            for ref in refs - billed_already:
                agent[ref] += minutes(b - a) / len(refs)
                total += minutes(b - a) / len(refs)
        streams[root], unmapped[root] = total, missed

    result, sums = [], defaultdict(float)
    for ref, task in tasks.items():
        attention = float(task.get('attentionMinutes', 0))
        share = policy['agentShare'] * agent[ref]
        top_up = bool(task.get('recorded'))
        duration = billed(attention + share, top_up, policy)
        dropped = attention + share if not duration else 0
        for name, value in (('attentionMinutes', attention), ('agentMinutes', agent[ref]),
                            ('agentShareMinutes', share), ('droppedMinutes', dropped),
                            ('durationMinutes', duration)):
            sums[name] += value
        result.append({'ref': ref, 'key': task.get('key'), 'attentionMinutes': round(attention, 1),
                       'agentMinutes': round(agent[ref], 1), 'agentShareMinutes': round(share, 1),
                       'topUp': top_up, 'durationMinutes': duration})
    totals = {name: round(value, 1) for name, value in sums.items()}
    totals['roundingMinutes'] = round(totals['durationMinutes'] + totals['droppedMinutes']
                                      - totals['attentionMinutes'] - totals['agentShareMinutes'], 1)
    return {
        'policy': policy,
        'tasks': result,
        # attention + agentShare - dropped + rounding = duration
        'totals': totals,
        'workstreams': {root: round(value, 1) for root, value in streams.items() if value},
        'unmappedThreads': [{'threadId': t, 'title': (threads.get(t) or {}).get('title'),
                             'scheduledOnly': bool((threads.get(t) or {}).get('scheduledOnly')),
                             'agentMinutes': round(m, 1)}
                            for t, m in sorted(unmapped.items(), key=lambda item: -item[1]) if m >= 0.05],
        'unknownThreads': sorted(t for t in claims if t not in threads),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    runs = commands.add_parser('runs', help="Print one environment's agent run intervals")
    runs.add_argument('--db', required=True, help="The environment's userdata/statev2.sqlite")
    runs.add_argument('--start', required=True, type=parse, help='ISO time with offset')
    runs.add_argument('--end', required=True, type=parse, help='ISO time with offset')
    plan = commands.add_parser('allocate', help='Give agent time to tasks and apply the policy')
    plan.add_argument('--runs', action='append', required=True, help='A runs output, repeatable')
    plan.add_argument('--tasks', required=True, help='JSON: tasks with attention, threads, recorded')
    plan.add_argument('--policy', default=str(DEFAULT_POLICY), help='Private billing policy JSON')
    args = parser.parse_args()
    if args.command == 'runs':
        if args.end <= args.start:
            parser.error('--end must be after --start')
        with connect(args.db) as db:
            output = collect_runs(db, (args.start, args.end))
    else:
        try:
            policy = load_policy(args.policy)
        except (OSError, ValueError) as error:
            parser.error(f'No usable billing policy ({error}). Use attention time only.')
        output = allocate([json.loads(Path(path).expanduser().read_text()) for path in args.runs],
                          json.loads(Path(args.tasks).expanduser().read_text()), policy)
    json.dump(output, sys.stdout, indent=2)
    print()


if __name__ == '__main__':
    main()
