import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtemp, readFile, rm, stat, symlink } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { KEYCHAIN_SERVICE, resolveCredential, validateLabel, validateToken } from '../scripts/auth.mjs';
import { SemblyError, createMcpClient, parseRpcBody, readRpcResponse, retryDelay } from '../scripts/mcp.mjs';
import { SemblyAuthError, createWebClient, pageScript } from '../scripts/web.mjs';
import { parseCommand } from '../scripts/sembly.mjs';
import {
  calendarDate, htmlToText, mcpTimeIso, meetingId, normalizeMcpMeeting, normalizeTranscript,
  renderText, selectSentences, timestamp,
} from '../scripts/meetings.mjs';

const skillDir = fileURLToPath(new URL('..', import.meta.url));
const cli = join(skillDir, 'scripts', 'sembly.mjs');
const fakeBsk = join(skillDir, 'tests', 'fake-bsk.mjs');

function sse(message, { keepOpen = false } = {}) {
  const encoder = new TextEncoder();
  const body = new ReadableStream({ start(controller) {
    controller.enqueue(encoder.encode(`event: message\ndata: ${JSON.stringify(message)}\n\n`));
    if (!keepOpen) controller.close();
  } });
  return new Response(body, { status: 200, headers: { 'content-type': 'text/event-stream' } });
}

function mcpFetch(handler) {
  const calls = [];
  const fetchImpl = async (url, request) => {
    const message = JSON.parse(request.body);
    calls.push({ url, headers: request.headers, message });
    if (message.id === undefined) return new Response(null, { status: 202 });
    if (message.method === 'initialize') {
      return new Response(JSON.stringify({ jsonrpc: '2.0', id: message.id, result: { protocolVersion: '2025-06-18', serverInfo: { name: 'Sembly MCP', version: 'x' } } }),
        { status: 200, headers: { 'content-type': 'application/json', 'mcp-session-id': 'sess-1' } });
    }
    return handler(message, request);
  };
  return { calls, fetchImpl };
}

test('parseCommand validates options per command', () => {
  const list = parseCommand(['list', '--from', '2026-10-01', '--to', '2026-10-14', '--title', 'Pricing']);
  assert.deepEqual(list.args, { from_date: '2026-10-01', to_date: '2026-10-14', title: 'Pricing', limit: 20 });
  assert.throws(() => parseCommand(['list', '--limit', '201']), /between 1 and 200/);
  assert.throws(() => parseCommand(['list', '--from', '2026-02-30']), /not a valid date/);
  assert.throws(() => parseCommand(['list', '--from', '2026-10-14', '--to', '2026-10-01']), /not be later/);
  assert.throws(() => parseCommand(['list', '--contains', 'x']), /not supported by list/);
  assert.throws(() => parseCommand(['verify', '--expect-email', 'a@example.com']), /add --web/);
  assert.throws(() => parseCommand(['auth', 'store', '--stdin']), /requires --account/);
  assert.throws(() => parseCommand(['search', 'x', '--browser', 'a', '--session', 'b']), /not both/);
  const tasks = parseCommand(['tasks', '--meeting', 'https://webapp.sembly.ai/notes/meeting/42/meeting-notes', '--all-accessible']);
  assert.deepEqual(tasks.args, { meeting_ids: [42], user_related_only: false, limit: 50 });
  const search = parseCommand(['search', 'pricing', '--participant', 'Jamie', '--participant', 'Alex Smith', '--all']);
  assert.deepEqual(search.search.variables.participants, ['Jamie', 'Alex Smith']);
  assert.equal(search.search.perPage, 50);
  assert.throws(() => parseCommand(['search', 'pricing', '--all', '--page', '2']), /omit --page/);
  const transcript = parseCommand(['transcript', '101', '--start', '10', '--end', '20']);
  assert.deepEqual(transcript.selection, { start: 10, end: 20 });
  assert.equal(transcript.web, true);
});

test('meeting IDs come from digits or Sembly meeting URLs only', () => {
  assert.equal(meetingId('16126815'), 16126815);
  assert.equal(meetingId('https://webapp.sembly.ai/notes/meeting/16126815/transcript'), 16126815);
  assert.equal(meetingId('https://webapp-eu.sembly.ai/notes/meeting/7'), 7);
  assert.throws(() => meetingId('http://webapp.sembly.ai/notes/meeting/7'), /HTTPS Sembly/);
  assert.throws(() => meetingId('https://evil.example/notes/meeting/7'), /HTTPS Sembly/);
  assert.throws(() => meetingId('https://webapp.sembly.ai/notes/home'), /\/notes\/meeting/);
  assert.throws(() => meetingId('abc'), /digits/);
});

test('dates and durations normalize to ISO and minutes', () => {
  assert.equal(calendarDate('2026-12-08', 'from'), '2026-12-08');
  assert.equal(mcpTimeIso('2026-12-08 15:34 (UTC)'), '2026-12-08T15:34:00Z');
  assert.equal(mcpTimeIso('soon'), null);
  const meeting = normalizeMcpMeeting({ id: 5, started_at: '2026-12-08 15:34 (UTC)', duration_seconds: 960 });
  assert.equal(meeting.duration_minutes, 16);
  assert.equal(meeting.url, 'https://webapp.sembly.ai/notes/meeting/5');
  assert.equal(timestamp(3725), '1:02:05');
  assert.equal(timestamp(null), '--:--');
});

test('credentials: env only without an account label; labels read Keychain only', () => {
  assert.throws(() => validateLabel('bad label'), /Account labels/);
  assert.throws(() => validateToken('two words'), /whitespace/);
  const calls = [];
  const run = (command, args) => {
    calls.push(args);
    if (!args.includes('-w')) return { status: 0, stdout: `keychain: x\n    "acct"<blob>="person@example.com"\n    "svce"<blob>="${KEYCHAIN_SERVICE}"\n` };
    return { status: 0, stdout: 'keychain-token\n' };
  };
  assert.deepEqual(resolveCredential(undefined, { env: { SEMBLY_MCP_TOKEN: 'env-token' }, platform: 'darwin', run }),
    { token: 'env-token', source: 'SEMBLY_MCP_TOKEN', account: null });
  assert.equal(calls.length, 0);
  assert.deepEqual(resolveCredential(undefined, { env: {}, platform: 'darwin', run }),
    { token: 'keychain-token', source: 'macOS Keychain', account: 'person@example.com' });
  assert.deepEqual(resolveCredential('work', { env: { SEMBLY_MCP_TOKEN: 'env-token' }, platform: 'darwin', run }).token, 'keychain-token');
  assert.ok(calls.at(-1).includes('work'));
  assert.throws(() => resolveCredential(undefined, { env: {}, platform: 'linux', run }), /SEMBLY_MCP_TOKEN/);
});

test('SSE bodies resolve at the matching message even if the stream stays open', async () => {
  assert.deepEqual(parseRpcBody('event: message\ndata: {"jsonrpc":"2.0","id":2,"result":{"ok":true}}\n\n', 'text/event-stream', 2).result, { ok: true });
  assert.equal(parseRpcBody('{"jsonrpc":"2.0","id":1,"result":{}}', 'application/json', 2), null);
  const message = await readRpcResponse(sse({ jsonrpc: '2.0', id: 3, result: { done: true } }, { keepOpen: true }), 3);
  assert.deepEqual(message.result, { done: true });
});

test('MCP client initializes once, carries the session, and returns structured results', async () => {
  const { calls, fetchImpl } = mcpFetch(message => sse({ jsonrpc: '2.0', id: message.id, result: {
    content: [{ type: 'text', text: '[]' }], structuredContent: { result: [{ id: 1 }] }, isError: false } }));
  const mcp = createMcpClient('secret-token', { fetchImpl });
  assert.deepEqual(await mcp.callTool('list_meetings', { limit: 1 }), [{ id: 1 }]);
  assert.deepEqual(await mcp.callTool('list_tasks', {}), [{ id: 1 }]);
  assert.deepEqual(calls.map(call => call.message.method), ['initialize', 'notifications/initialized', 'tools/call', 'tools/call']);
  assert.equal(calls[0].headers.Authorization, 'Bearer secret-token');
  assert.equal(calls[2].headers['Mcp-Session-Id'], 'sess-1');
  await assert.rejects(mcp.callTool('delete_meeting', {}), /Unsupported Sembly MCP tool/);
});

test('MCP errors are explicit and never echo the token', async () => {
  const unauthorized = createMcpClient('secret-token', { fetchImpl: async () => new Response('', { status: 401 }) });
  await assert.rejects(unauthorized.callTool('list_meetings'), error => error instanceof SemblyError && /rejected the MCP token/.test(error.message) && error.status === 401);
  const { fetchImpl: toolError } = mcpFetch(message => sse({ jsonrpc: '2.0', id: message.id, result: {
    content: [{ type: 'text', text: 'Meeting not found or not accessible by the user.' }], isError: true } }));
  await assert.rejects(createMcpClient('secret-token', { fetchImpl: toolError }).callTool('get_meeting', { meeting_id: 1 }), /not accessible/);
  const { fetchImpl: rpcError } = mcpFetch(message => sse({ jsonrpc: '2.0', id: message.id, error: { code: -32602, message: 'bad secret-token arg' } }));
  await assert.rejects(createMcpClient('secret-token', { fetchImpl: rpcError }).callTool('list_meetings'), error =>
    error.message === 'bad [redacted] arg' && error.code === -32602);
  const network = createMcpClient('secret-token', { fetchImpl: async () => { throw new Error('secret-token down'); } });
  await assert.rejects(network.callTool('list_meetings'), error => !error.message.includes('secret-token'));
});

test('MCP rate limits retry within budget and stop on long blocks', async () => {
  assert.equal(retryDelay(new Response('', { status: 429, headers: { 'retry-after': '3' } })), 3);
  let limited = 0;
  const waits = [];
  const { fetchImpl } = mcpFetch(message => {
    if (limited++ === 0) return new Response('', { status: 429, headers: { 'retry-after': '2' } });
    return sse({ jsonrpc: '2.0', id: message.id, result: { structuredContent: { result: [] } } });
  });
  const mcp = createMcpClient('t', { fetchImpl, sleep: async ms => waits.push(ms) });
  assert.deepEqual(await mcp.callTool('list_meetings'), []);
  assert.deepEqual(waits, [2000]);
  const blocked = createMcpClient('t', { fetchImpl: async () => new Response('', { status: 429, headers: { 'retry-after': '120' } }), sleep: async () => assert.fail('should not wait') });
  await assert.rejects(blocked.callTool('list_meetings'), error => error.retryAfterSeconds === 120);
});

function fakeRun(responses) {
  const calls = [];
  const run = args => {
    calls.push(args);
    const next = responses[args[0] === 'session' ? `session ${args[1]}` : args[0]];
    const value = typeof next === 'function' ? next(args, calls) : next;
    if (value instanceof Error) return { status: 1, stdout: JSON.stringify({ code: 'x', message: value.message }), stderr: '' };
    return { status: 0, stdout: JSON.stringify(value ?? {}), stderr: '' };
  };
  return { calls, run };
}

test('web client starts, queries in-page, and stops its own bsk session', async () => {
  const { calls, run } = fakeRun({
    'session start': { session_id: 's1' },
    open: { session_id: 's1', context_id: 'c1', url: 'https://webapp.sembly.ai/notes/home' },
    evaluate: { ok: true, value: { status: 200, path: '/notes/home', body: { data: { me: { email: 'a@example.com' } } } } },
    'session stop': {},
  });
  const web = createWebClient({ browser: 'abc123', run, pause: () => {} });
  assert.deepEqual(await web.query('Me', 'query Me { me { email } }'), { me: { email: 'a@example.com' } });
  web.close();
  assert.deepEqual(calls.map(args => args.slice(0, 2).join(' ')), ['session start', 'open https://webapp.sembly.ai/notes/home', 'evaluate ' + calls[2][1], 'session stop']);
  assert.ok(calls[2].includes('--context') && calls[2].includes('c1'));
  await assert.rejects(createWebClient({ browser: 'abc', run }).query('M', 'mutation M { x }'), /read-only/);
  assert.throws(() => createWebClient({}), /--browser/);
});

test('web client recovers from SPA redirects and reloads Sembly when the tab drifted', async () => {
  let evaluations = 0;
  let syncs = 0;
  const { calls, run } = fakeRun({
    'session start': { session_id: 's1' },
    open: (args, all) => all.filter(call => call[0] === 'open').length === 1 ? new Error('The initial task tab changed; synchronize before acting') : { session_id: 's1', context_id: 'c3', url: 'https://webapp.sembly.ai/notes/home' },
    sync: () => (++syncs === 1 ? new Error('Page frames cannot be observed: 0 (about:)') : { session_id: 's1', context_id: 'c2' }),
    evaluate: () => (++evaluations === 1
      ? { ok: true, value: { sembly_cli: 'wrong_origin', origin: 'https://example.com' } }
      : { ok: true, value: { status: 200, path: '/notes/home', body: { data: { ok: true } } } }),
    'session stop': {},
  });
  const pauses = [];
  const web = createWebClient({ browser: 'abc', run, pause: ms => pauses.push(ms) });
  assert.deepEqual(await web.query('Q', 'query Q { ok }'), { ok: true });
  web.close();
  assert.deepEqual(pauses, [1000]);
  assert.equal(calls.filter(args => args[0] === 'open').length, 2);
  assert.equal(calls.at(-1)[1], 'stop');
});

test('web client reports sign-in walls and GraphQL errors', async () => {
  const signedOut = fakeRun({ 'session start': { session_id: 's' }, open: { session_id: 's', context_id: 'c', url: 'https://webapp.sembly.ai/login' }, 'session stop': {} });
  const web = createWebClient({ browser: 'abc', run: signedOut.run });
  await assert.rejects(web.query('Q', 'query Q { ok }'), error => error instanceof SemblyAuthError && error.url.endsWith('/login'));
  web.close();
  assert.equal(signedOut.calls.at(-1)[1], 'stop');
  const failing = fakeRun({ 'session start': { session_id: 's' }, open: { session_id: 's', context_id: 'c', url: 'https://webapp.sembly.ai/notes/home' },
    evaluate: { ok: true, value: { status: 200, body: { errors: [{ messages: ['Unknown operation named "x".'] }] } } } });
  await assert.rejects(createWebClient({ browser: 'abc', run: failing.run }).query('Q', 'query Q { ok }'), /Unknown operation/);
  const reused = fakeRun({ sync: { session_id: 'mine', context_id: 'c' }, evaluate: { ok: true, value: { status: 200, body: { data: {} } } } });
  const borrowed = createWebClient({ session: 'mine', run: reused.run });
  await borrowed.query('Q', 'query Q { ok }');
  borrowed.close();
  assert.ok(!reused.calls.some(args => args[0] === 'session'), 'a caller-supplied session is never stopped');
});

test('page scripts embed caller values as data, not code', () => {
  const hostile = '"); fetch("https://evil.example"); ("';
  const script = pageScript('https://webapp.sembly.ai', { operationName: 'Q', query: 'query Q { ok }', variables: { search: hostile } });
  const payload = JSON.parse(script.match(/const payload = (.*);\n/)[1]);
  assert.equal(payload.variables.search, hostile);
  assert.doesNotThrow(() => new Function(`return ${script}`));
});

test('transcripts merge cross-talk, filter, and render with timestamps', () => {
  const speaker = name => ({ id: name, name, user: name === 'Jamie' ? { email: 'jamie@example.com' } : null });
  const transcript = normalizeTranscript({
    meeting: { id: '9', title: 'Sync', startedAt: '2026-10-14T15:00:00+00:00', finishedAt: '2026-10-14T15:10:00+00:00' },
    diarizationItems: [
      { id: '2', startTime: 20, endTime: 25, word: 'Second point.', participant: speaker('Alex'), secondaryCrossTalkItems: [] },
      { id: '1', startTime: 5, endTime: 9, word: 'Pricing first.', participant: speaker('Jamie'),
        secondaryCrossTalkItems: [{ id: '1b', startTime: 6, endTime: 7, word: 'Agreed.', participant: speaker('Alex') }] },
    ],
  }, 9);
  assert.deepEqual(transcript.sentences.map(entry => [entry.index, entry.text, entry.cross_talk]),
    [[0, 'Pricing first.', false], [1, 'Agreed.', true], [2, 'Second point.', false]]);
  assert.equal(transcript.duration_minutes, 10);
  assert.equal(transcript.transcript_url, 'https://webapp.sembly.ai/notes/meeting/9/transcript');
  assert.deepEqual(transcript.speakers, [{ name: 'Jamie', email: 'jamie@example.com' }, { name: 'Alex', email: null }]);
  assert.deepEqual(selectSentences(transcript.sentences, { contains: 'PRICING' }).map(entry => entry.index), [0]);
  assert.deepEqual(selectSentences(transcript.sentences, { speaker: 'alex', start: 10 }).map(entry => entry.index), [2]);
  assert.match(renderText('transcript', transcript, 'text'), /\[00:06–00:07\] Alex \(cross-talk\): Agreed\./);
  assert.throws(() => normalizeTranscript({ meeting: null, diarizationItems: [] }, 9), /not found/);
});

test('minutes HTML renders as readable text', () => {
  assert.equal(htmlToText('<p><h2><b>Summary</b></h2></p><ul><li>A &amp; B</li><li>C&#39;s</li></ul>', true), '#### Summary\n\n- A & B\n- C\'s');
});

function runCli(args, { env = {}, imports = true, cwd = skillDir } = {}) {
  return spawnSync(process.execPath, [...(imports ? ['--import', join(skillDir, 'tests', 'mock-mcp.mjs')] : []), cli, ...args], {
    cwd, encoding: 'utf8', env: { PATH: process.env.PATH, HOME: process.env.HOME, SEMBLY_MCP_TOKEN: 'fixture-token', ...env },
  });
}

test('CLI token commands run end to end against the mock MCP server', () => {
  const list = runCli(['list', '--format', 'text']);
  assert.equal(list.status, 0, list.stderr);
  assert.match(list.stdout, /2026-10-14T15:00:00Z \| Pricing discussion \| 101\nhttps:\/\/webapp\.sembly\.ai\/notes\/meeting\/101/);
  const summary = runCli(['summary', '101', '--format', 'markdown']);
  assert.equal(summary.status, 0, summary.stderr);
  assert.match(summary.stdout, /## Decisions\n- Keep two tiers\./);
  assert.match(summary.stdout, /- Discussed pricing & packaging\./);
  assert.match(summary.stdout, /- Prepare options \(to Jamie, by Owner\) — due: Friday/);
  const verify = JSON.parse(runCli(['verify']).stdout);
  assert.deepEqual(verify.mcp.tools, ['list_meetings', 'get_meeting', 'list_tasks']);
  assert.equal(verify.mcp.source, 'SEMBLY_MCP_TOKEN');
  const bad = runCli(['list', '--limit', '0']);
  assert.equal(bad.status, 1);
  assert.match(JSON.parse(bad.stderr).error.message, /between 1 and 200/);
});

test('CLI browser commands use bsk and stop their session', async () => {
  const dir = await mkdtemp(join(tmpdir(), 'sembly-test-'));
  try {
    const log = join(dir, 'bsk.log');
    const env = { SEMBLY_BSK_BIN: fakeBsk, FAKE_BSK_LOG: log };
    const transcript = runCli(['transcript', '101', '--browser', 'abc', '--expect-email', 'owner@example.com', '--format', 'text'], { env });
    assert.equal(transcript.status, 0, transcript.stderr);
    assert.match(transcript.stdout, /\[00:10–00:13\] Jamie: Prepare pricing options\./);
    const search = JSON.parse(runCli(['search', 'pricing', '--browser', 'abc'], { env }).stdout);
    assert.equal(search.signed_in_as.email, 'owner@example.com');
    assert.equal(search.pagination.complete, true);
    assert.equal(search.meetings[0].search_counter, 2);
    const mismatch = runCli(['search', 'pricing', '--browser', 'abc', '--expect-email', 'other@example.com'], { env });
    assert.equal(mismatch.status, 1);
    const calls = (await readFile(log, 'utf8')).trim().split('\n').map(line => JSON.parse(line));
    assert.equal(calls.filter(args => args[0] === 'session' && args[1] === 'start').length, 3);
    assert.equal(calls.filter(args => args[0] === 'session' && args[1] === 'stop').length, 3);
  } finally {
    await rm(dir, { recursive: true, force: true });
  }
});

test('CLI writes private files, refuses overwrite, and runs through a symlinked skills folder', async () => {
  const dir = await mkdtemp(join(tmpdir(), 'sembly-test-'));
  try {
    const output = join(dir, 'meetings.json');
    assert.equal(runCli(['list', '--output', output]).status, 0);
    assert.equal((await stat(output)).mode & 0o777, 0o600);
    assert.equal(runCli(['list', '--output', output]).status, 1);
    const linked = join(dir, 'linked-skill');
    await symlink(skillDir, linked);
    const result = spawnSync(process.execPath, ['--import', join(skillDir, 'tests', 'mock-mcp.mjs'), join(linked, 'scripts', 'sembly.mjs'), 'list'], {
      encoding: 'utf8', env: { PATH: process.env.PATH, SEMBLY_MCP_TOKEN: 'fixture-token' },
    });
    assert.equal(result.status, 0, result.stderr);
    assert.equal(JSON.parse(result.stdout).meetings[0].id, 101);
  } finally {
    await rm(dir, { recursive: true, force: true });
  }
});
