import { WEB_ORIGINS } from './web.mjs';

const WEB_HOSTS = new Map(Object.entries(WEB_ORIGINS).map(([region, origin]) => [new URL(origin).hostname, region]));

export const ME_QUERY = 'query SemblyCliMe { me { id email fullName } }';

export const SEARCH_QUERY = `query SemblyCliSearch($search: String, $startDate: Date, $endDate: Date,
  $participants: [String!], $page: Int, $perPage: Int, $statuses: [MeetingStatuses!], $orderBy: String) {
  meetingsPaginated(search: $search, startDate: $startDate, endDate: $endDate, participants: $participants,
    page: $page, perPage: $perPage, statuses: $statuses, orderBy: $orderBy) {
    page pages hasNext numObjects
    objects {
      id title status startedAt finishedAt searchCounter
      owner { fullName }
      accessItems { email user { fullName } }
      agentCall { platform }
      team { name }
      processingResults { mainLanguage processedTranscribing processedMeetingNotes }
    }
  }
}`;

const PARTICIPANT = 'id name user { email }';
export const TRANSCRIPT_QUERY = `query SemblyCliTranscript($id: ID!) {
  meeting(id: $id) {
    id title status startedAt finishedAt
    owner { fullName }
    processingResults { mainLanguage processedTranscribing }
  }
  diarizationItems(meeting: $id) {
    id startTime endTime word isCrossTalk
    participant { ${PARTICIPANT} }
    secondaryCrossTalkItems { id startTime endTime word participant { ${PARTICIPANT} } }
  }
}`;

export function meetingUrl(id, region = 'us', view = '') {
  return `${WEB_ORIGINS[region]}/notes/meeting/${id}${view ? `/${view}` : ''}`;
}

export function meetingId(value) {
  if (typeof value === 'number' && Number.isSafeInteger(value) && value > 0) return value;
  if (typeof value !== 'string' || !value.trim()) throw new Error('Supply a Sembly meeting ID or meeting URL.');
  value = value.trim();
  if (/^https?:\/\//i.test(value)) {
    const url = new URL(value);
    if (url.protocol !== 'https:' || !WEB_HOSTS.has(url.hostname) || url.username || url.password) {
      throw new Error('Expected an HTTPS Sembly web-app meeting URL.');
    }
    const match = url.pathname.match(/^\/notes\/meeting\/(\d+)(?:\/[^/]*)?\/?$/);
    if (!match) throw new Error('Expected a Sembly /notes/meeting/<id> URL.');
    value = match[1];
  }
  if (!/^\d{1,15}$/.test(value)) throw new Error('Invalid Sembly meeting ID (expected digits).');
  return Number(value);
}

export function calendarDate(value, name) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value ?? '')) throw new Error(`--${name} must be a YYYY-MM-DD date.`);
  const date = new Date(`${value}T00:00:00Z`);
  if (!Number.isFinite(date.getTime()) || date.toISOString().slice(0, 10) !== value) throw new Error(`--${name} is not a valid date.`);
  return value;
}

// MCP timestamps look like "2026-12-08 15:34 (UTC)".
export function mcpTimeIso(value) {
  const match = /^(\d{4}-\d{2}-\d{2}) (\d{2}:\d{2}) \(UTC\)$/.exec(value ?? '');
  return match ? `${match[1]}T${match[2]}:00Z` : null;
}

export function normalizeMcpMeeting(meeting, region = 'us') {
  return {
    ...meeting,
    started_at_iso: mcpTimeIso(meeting.started_at),
    finished_at_iso: mcpTimeIso(meeting.finished_at),
    duration_minutes: typeof meeting.duration_seconds === 'number' ? Math.round(meeting.duration_seconds / 6) / 10 : null,
    url: meetingUrl(meeting.id, region),
  };
}

export function normalizeSearchMeeting(meeting, region = 'us') {
  const start = Date.parse(meeting.startedAt ?? '');
  const end = Date.parse(meeting.finishedAt ?? '');
  return {
    id: Number(meeting.id),
    title: meeting.title ?? null,
    status: meeting.status ?? null,
    started_at_iso: Number.isFinite(start) ? new Date(start).toISOString() : null,
    finished_at_iso: Number.isFinite(end) ? new Date(end).toISOString() : null,
    duration_minutes: Number.isFinite(start) && Number.isFinite(end) ? Math.round((end - start) / 6000) / 10 : null,
    owner_name: meeting.owner?.fullName ?? null,
    participants: (meeting.accessItems ?? []).map(item => ({ email: item.email ?? null, name: item.user?.fullName ?? null })),
    platform: meeting.agentCall?.platform ?? null,
    team: meeting.team?.name ?? null,
    language: meeting.processingResults?.mainLanguage ?? null,
    transcribed: meeting.processingResults?.processedTranscribing ?? null,
    search_counter: meeting.searchCounter ?? null,
    url: meetingUrl(meeting.id, region),
  };
}

function sentence(item, crossTalk) {
  return {
    id: item.id,
    speaker_name: item.participant?.name ?? null,
    speaker_email: item.participant?.user?.email ?? null,
    text: item.word ?? '',
    start_time: typeof item.startTime === 'number' ? item.startTime : null,
    end_time: typeof item.endTime === 'number' ? item.endTime : null,
    cross_talk: crossTalk,
  };
}

export function normalizeTranscript(data, id, region = 'us') {
  if (!data.meeting) throw new Error(`Meeting ${id} was not found or is not accessible to the signed-in account.`);
  const items = data.diarizationItems ?? [];
  const sentences = items.flatMap(item => [
    sentence(item, Boolean(item.isCrossTalk)),
    ...(item.secondaryCrossTalkItems ?? []).map(extra => sentence(extra, true)),
  ]).sort((a, b) => (a.start_time ?? Infinity) - (b.start_time ?? Infinity))
    .map((entry, index) => ({ index, ...entry }));
  const speakers = [...new Map(sentences.map(entry => [entry.speaker_name ?? '', { name: entry.speaker_name, email: entry.speaker_email }])).values()];
  const meeting = normalizeSearchMeeting({ ...data.meeting, id: data.meeting.id ?? id }, region);
  return {
    id: meeting.id, title: meeting.title, status: meeting.status,
    started_at_iso: meeting.started_at_iso, finished_at_iso: meeting.finished_at_iso,
    duration_minutes: meeting.duration_minutes, owner_name: meeting.owner_name,
    language: meeting.language, transcribed: meeting.transcribed,
    url: meetingUrl(meeting.id, region), transcript_url: meetingUrl(meeting.id, region, 'transcript'),
    speakers, sentences,
  };
}

export function timestamp(seconds) {
  const number = Number(seconds);
  if (seconds == null || !Number.isFinite(number) || number < 0) return '--:--';
  const total = Math.floor(number);
  const h = Math.floor(total / 3600);
  const m = Math.floor(total / 60) % 60;
  const s = total % 60;
  return `${h ? `${h}:` : ''}${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
}

export function selectSentences(sentences, { contains, speaker, start, end } = {}) {
  return sentences.filter(entry =>
    (!contains || entry.text.toLocaleLowerCase().includes(contains.toLocaleLowerCase())) &&
    (!speaker || (entry.speaker_name ?? '').toLocaleLowerCase().includes(speaker.toLocaleLowerCase())) &&
    (start === undefined || (entry.end_time != null && entry.end_time >= start)) &&
    (end === undefined || (entry.start_time != null && entry.start_time <= end)));
}

function header(meeting, markdown) {
  return [markdown ? `# ${meeting.title ?? 'Untitled meeting'}` : meeting.title ?? 'Untitled meeting',
    `Date: ${meeting.started_at_iso ?? 'Unknown'}`,
    `Duration: ${meeting.duration_minutes ?? 'Unknown'} minutes`,
    `Source: ${meeting.transcript_url ?? meeting.url}`, ''];
}

const ENTITIES = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ' };

// Sembly minutes are HTML; text and Markdown exports get a readable rendering (JSON keeps the HTML).
export function htmlToText(html, markdown = false) {
  return String(html ?? '')
    .replace(/<h([1-3])[^>]*>([\s\S]*?)<\/h\1>/gi, (_, level, inner) => `\n${markdown ? `${'#'.repeat(Number(level) + 2)} ` : ''}${inner}\n`)
    .replace(/<li[^>]*>/gi, '\n- ')
    .replace(/<br\s*\/?>|<\/p>|<\/ul>|<\/ol>/gi, '\n')
    .replace(/<[^>]+>/g, '')
    .replace(/&(#\d+|#x[\da-f]+|\w+);/gi, (match, entity) => entity[0] === '#'
      ? String.fromCodePoint(entity[1].toLowerCase() === 'x' ? parseInt(entity.slice(2), 16) : Number(entity.slice(1)))
      : ENTITIES[entity.toLowerCase()] ?? match)
    .replace(/[ \t]+\n/g, '\n').replace(/\n{3,}/g, '\n\n').trim();
}

const KEY_ITEMS = [['decisions', 'Decisions'], ['issues', 'Issues'], ['risks', 'Risks'],
  ['requirements', 'Requirements'], ['highlights', 'Highlights'], ['noteworthy_details', 'Noteworthy details']];

function taskLine(task) {
  const who = [task.assigned_to && `to ${task.assigned_to}`, task.assigned_by && `by ${task.assigned_by}`].filter(Boolean).join(', ');
  const when = task.due_date ?? task.raw_timing ?? task.timing;
  return `- ${task.title}${who ? ` (${who})` : ''}${when ? ` — due: ${when}` : ''}${task.description ? `\n  ${task.description}` : ''}`;
}

export function renderText(command, result, format) {
  const markdown = format === 'markdown';
  const heading = name => markdown ? `## ${name}` : `${name}:`;
  if (command === 'list' || command === 'search') {
    const lines = result.meetings.map(meeting => `${meeting.started_at_iso ?? 'Unknown date'} | ${meeting.title ?? 'Untitled'} | ${meeting.id}\n${meeting.url}`);
    return `${lines.join('\n\n') || 'No meetings matched.'}\n\nCoverage: ${JSON.stringify(result.pagination)}\n`;
  }
  if (command === 'tasks') {
    const lines = result.tasks.map(task => `${taskLine(task)}\n  Meeting: ${task.meeting_title} (${task.meeting_url})`);
    return `${lines.join('\n') || 'No tasks matched.'}\n\nCoverage: ${JSON.stringify(result.pagination)}\n`;
  }
  if (command === 'summary') {
    const lines = header({ ...result.metadata, url: result.url }, markdown);
    lines.push(`Participants: ${(result.metadata.participants ?? []).join(', ') || 'Unknown'}`, '');
    for (const minutes of result.minutes ?? []) lines.push(heading(`Minutes (${minutes.type})`), htmlToText(minutes.text, markdown), '');
    for (const [key, label] of KEY_ITEMS) {
      if (result[key]?.length) {
        lines.push(heading(label), ...result[key].map(item => `- ${item.text}${item.details ? ` — ${item.details}` : ''}`), '');
      }
    }
    lines.push(heading('Tasks'), ...(result.tasks?.length ? result.tasks.map(taskLine) : ['No tasks returned by Sembly.']));
    return lines.join('\n') + '\n';
  }
  if (command === 'transcript') {
    const lines = header(result, markdown);
    lines.push(heading('Transcript'));
    if (!result.sentences.length) lines.push('No transcript sentences returned for this selection.');
    for (const entry of result.sentences) {
      lines.push(`[${timestamp(entry.start_time)}–${timestamp(entry.end_time)}] ${entry.speaker_name || 'Unknown speaker'}${entry.cross_talk ? ' (cross-talk)' : ''}: ${entry.text}`);
    }
    return lines.join('\n') + '\n';
  }
  return JSON.stringify(result, null, 2) + '\n';
}
