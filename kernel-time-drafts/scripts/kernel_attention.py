#!/usr/bin/env python3
"""Read one window of Kernel's attention ledger and combine it with T3 attention evidence.

Read-only. Pages through `GET /attention/observations`, keeps the latest revision of each
observation, and prints JSON:

- threads: T3 views and listens per thread. With --t3 (the output of t3_attention.py, one file
  per environment), each T3 thread keeps its messages and touches, and its attended time becomes
  the union of both logs, so time seen by both is counted once.
- outsideT3: the ledger's other lanes (meetings, Kernel pages, estimated message composing, apps
  in front), with their organization, project or task hints.
- coverage: per local day, the lanes that had time and the standing gaps that apply.

The API key comes from KERNEL_AGENT_API_KEY and is never printed. --observations and --coverage
read saved API responses instead of calling Kernel.
"""

import argparse
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
import json
import os
from pathlib import Path
import sys
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t3_attention import PRESENCE_WINDOW, iso, merge, parse  # noqa: E402

API = 'https://app.krnl.work/api/v1'
T3_SOURCES = {'t3_view', 't3_listen'}
PAGE_DAYS = 31


def minutes(intervals):
    return round(sum((e - s).total_seconds() for s, e in intervals) / 60, 1)


def subtract(intervals, cover):
    """The parts of merged `intervals` that no merged `cover` interval overlaps."""
    result = []
    for start, end in intervals:
        pieces = [(start, end)]
        for c_start, c_end in cover:
            pieces = [p for s, e in pieces
                      for p in ((s, min(e, c_start)), (max(s, c_end), e)) if p[0] < p[1]]
        result += pieces
    return result


def get(path, key, base):
    request = urllib.request.Request(f'{base}{path}', headers={
        'Authorization': f'Bearer {key}', 'Accept': 'application/json'})
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def fetch_observations(window, key, base):
    observations, start = [], window[0]
    while start < window[1]:
        end = min(window[1], start + timedelta(days=PAGE_DAYS))
        cursor = None
        while True:
            query = {'from': start.astimezone(timezone.utc).isoformat(),
                     'to': end.astimezone(timezone.utc).isoformat(), 'limit': 200}
            if cursor:
                query['cursor'] = cursor
            page = get(f'/attention/observations?{urllib.parse.urlencode(query)}', key, base)
            observations += page['data']
            cursor = page.get('nextCursor')
            if not cursor:
                break
        start = end
    return observations


def local_days(window, zone):
    day, last = window[0].astimezone(zone).date(), (window[1] - timedelta(microseconds=1)).astimezone(zone).date()
    while day <= last:
        yield day
        day += timedelta(days=1)


def fetch_coverage(window, zone, key, base):
    weeks = sorted({d - timedelta(days=d.weekday()) for d in local_days(window, zone)})
    return [get(f'/attention/weeks/{week.isoformat()}/coverage', key, base)['data']['coverage']
            for week in weeks if week <= date.today()]


def latest_revisions(observations):
    latest = {}
    for item in observations:
        key = (item['source'], item['sourceKey'])
        if key not in latest or item['revision'] > latest[key]['revision']:
            latest[key] = item
    return sorted(latest.values(), key=lambda item: item['startedAt'])


def load_t3(paths):
    threads = {}
    for path in paths:
        for thread in json.loads(Path(path).read_text())['threads']:
            if thread['threadId'] in threads:
                raise SystemExit(f'Thread {thread["threadId"]} appears in more than one --t3 file')
            threads[thread['threadId']] = thread
    return threads


def combine(observations, t3_threads, window, zone, coverage=()):
    observations = [o for o in latest_revisions(observations)
                    if window[0] <= parse(o['startedAt']) < window[1]]
    presence = []
    for thread in t3_threads.values():
        presence += [(parse(s), parse(e)) for s, e in thread.get('attended', [])]
        presence += [(parse(at), parse(at)) for at in thread.get('userMessages', [])]
        presence += [(parse(t['at']), parse(t['at'])) for t in thread.get('touches', [])]
    for item in observations:
        if item['source'] != 't3_listen' and item.get('measured', True):
            presence.append((parse(item['startedAt']), parse(item['endedAt'])))

    def present(start, end):
        return any(s - PRESENCE_WINDOW <= end and start <= e + PRESENCE_WINDOW for s, e in presence)

    kernel_threads, uncounted = defaultdict(list), defaultdict(list)
    outside, lanes = defaultdict(list), defaultdict(lambda: {'observations': 0, 'seconds': 0.0})
    for item in observations:
        # t3_attention.py prints whole seconds; truncate the same way so shared time lines up.
        start = parse(item['startedAt']).replace(microsecond=0)
        end = parse(item['endedAt']).replace(microsecond=0)
        lane = lanes[item['source']]
        lane['observations'] += 1
        lane['seconds'] += (end - start).total_seconds()
        if item['source'] in T3_SOURCES:
            details = item.get('details') or {}
            counted = item['source'] == 't3_view' or details.get('startedBy') == 'user' or present(start, end)
            if item.get('threadId'):
                (kernel_threads if counted else uncounted)[item['threadId']].append((start, end))
        else:
            outside[item['source']].append({
                'start': iso(start, zone), 'end': iso(end, zone),
                'minutes': round((end - start).total_seconds() / 60, 1),
                'measured': item.get('measured'), 'appClass': item.get('appClass'),
                'area': item.get('area'), 'organizationId': item.get('organizationId'),
                'projectId': item.get('projectId'), 'taskId': item.get('taskId'),
                'details': item.get('details') or {},
            })

    threads = []
    for thread_id in set(t3_threads) | set(kernel_threads) | set(uncounted):
        base = dict(t3_threads.get(thread_id) or {'threadId': thread_id, 'title': None, 'project': None})
        t3_attended = [(parse(s), parse(e)) for s, e in base.get('attended', [])]
        kernel_attended = merge(kernel_threads.get(thread_id, []))
        combined = merge(t3_attended + [(s, e) for s, e in kernel_attended])
        base.update({
            'attendedMinutes': minutes(combined),
            'attended': [[iso(s, zone), iso(e, zone)] for s, e in combined],
            't3Minutes': minutes(t3_attended) if thread_id in t3_threads else None,
            'kernelMinutes': minutes(kernel_attended),
            'kernelOnly': [[iso(s, zone), iso(e, zone)]
                           for s, e in subtract(kernel_attended, merge(t3_attended))],
            # Autoplay listens with no other sign of the user nearby: not attended time.
            'kernelUncountedListenMinutes': minutes(merge(uncounted.get(thread_id, []))),
        })
        threads.append(base)
    def first_seen(thread):
        times = [s for s, _ in thread['attended']] + thread.get('userMessages', [])
        times += [touch['at'] for touch in thread.get('touches', [])] + thread.get('switches', [])
        return min((parse(t) for t in times), default=window[1])

    threads.sort(key=first_seen)

    days = {d.isoformat() for d in local_days(window, zone)}
    report = {'days': [], 'standingGaps': [], 'longMobileViews': []}
    for week in coverage:
        report['days'] += [d for d in week['days'] if d['day'] in days]
        report['standingGaps'] += [g for g in week['standingGaps']
                                   if g.get('applies') and g not in report['standingGaps']]
        report['longMobileViews'] += week.get('longMobileViews', [])

    return {
        'window': [iso(window[0], zone), iso(window[1], zone)],
        'lanes': {source: {'observations': lane['observations'],
                           'minutes': round(lane['seconds'] / 60, 1)}
                  for source, lane in lanes.items()},
        'threads': threads,
        'outsideT3': dict(outside),
        'coverage': report,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--start', required=True, type=parse, help='ISO time with offset')
    parser.add_argument('--end', required=True, type=parse, help='ISO time with offset')
    parser.add_argument('--tz', default='America/Toronto', help='Timezone for days and printed times')
    parser.add_argument('--t3', action='append', default=[],
                        help='t3_attention.py output for one environment; repeat per environment')
    parser.add_argument('--observations', help='Saved observations (a JSON list or API page) instead of the API')
    parser.add_argument('--coverage', help='Saved coverage objects (a JSON list) instead of the API')
    parser.add_argument('--api', default=os.environ.get('KERNEL_API_URL', API))
    args = parser.parse_args()
    if args.end <= args.start:
        parser.error('--end must be after --start')
    zone, window = ZoneInfo(args.tz), (args.start, args.end)
    key = os.environ.get('KERNEL_AGENT_API_KEY')
    if (not args.observations or not args.coverage) and not key:
        parser.error('KERNEL_AGENT_API_KEY is not set; run through `zsh -lic` or pass saved files')
    if args.observations:
        saved = json.loads(Path(args.observations).read_text())
        observations = saved['data'] if isinstance(saved, dict) else saved
    else:
        observations = fetch_observations(window, key, args.api)
    coverage = (json.loads(Path(args.coverage).read_text()) if args.coverage
                else fetch_coverage(window, zone, key, args.api))
    print(json.dumps(combine(observations, load_t3(args.t3), window, zone, coverage), indent=2))


if __name__ == '__main__':
    main()
