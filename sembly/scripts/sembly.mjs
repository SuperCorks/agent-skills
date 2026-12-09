#!/usr/bin/env node
import { parseArgs } from 'node:util';
import { writeFile } from 'node:fs/promises';
import { realpathSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { KEYCHAIN_SERVICE, resolveCredential, storeCredential, validateLabel, validateToken } from './auth.mjs';
import { MCP_ENDPOINTS, createMcpClient } from './mcp.mjs';
import { createWebClient } from './web.mjs';
import {
  ME_QUERY, SEARCH_QUERY, TRANSCRIPT_QUERY, calendarDate, meetingId, meetingUrl,
  normalizeMcpMeeting, normalizeSearchMeeting, normalizeTranscript, renderText, selectSentences,
} from './meetings.mjs';

const HELP = `Sembly CLI (Node.js 20+, no npm dependencies)

Token commands (Sembly's hosted read-only MCP server):
  verify [--web]                      Check the MCP token; --web also checks the browser sign-in
  auth store --stdin --account <label>
                                      Verify and store an MCP token in macOS Keychain
  list                                List processed meetings, newest first
  summary <id-or-url>                 Meeting minutes, key items, and tasks
  tasks                               Tasks from meetings (assigned by/to you by default)

Browser commands (signed-in Sembly web app through BrowserSkill bsk):
  search <text>                       Search meeting titles and transcript content
  transcript <id-or-url>              Read a transcript with speakers and times

Common:
  --account <label>                   Keychain account for the MCP token
  --region us|eu                      Sembly data region (default: us)
  --format json|text|markdown         Output format (default: json)
  --output <path>                     Write a new file with mode 0600

list:      --from <YYYY-MM-DD> --to <YYYY-MM-DD> --title <substring> --limit <1..200> (default 20)
tasks:     --meeting <id-or-url> (repeatable) --contains <text> --created-from/--created-to
           --due-from/--due-to <YYYY-MM-DD> --all-accessible --limit <1..200> (default 50)
Browser:   --browser <bsk instance id or label> | --session <bsk session id>
           --expect-email <email>     Require the signed-in Sembly account to match
search:    --from --to <YYYY-MM-DD> --participant <name> (repeatable; all must match)
           --page <n> --per-page <1..50> (default 20) | --all --max-pages <1..50> (default 10)
transcript: --contains <text> --speaker <name> --start <seconds> --end <seconds>

Token resolution: --account reads only that Keychain account in service
'${KEYCHAIN_SERVICE}'. Without it: SEMBLY_MCP_TOKEN, then the first Keychain entry
for the service. The browser session's cookies never leave the browser.
`;

const options = {
  help: { type: 'boolean', short: 'h' },
  account: { type: 'string' }, region: { type: 'string' },
  format: { type: 'string' }, output: { type: 'string' }, stdin: { type: 'boolean' },
  web: { type: 'boolean' }, browser: { type: 'string' }, session: { type: 'string' },
  'expect-email': { type: 'string' },
  from: { type: 'string' }, to: { type: 'string' }, title: { type: 'string' }, limit: { type: 'string' },
  meeting: { type: 'string', multiple: true }, contains: { type: 'string' },
  'created-from': { type: 'string' }, 'created-to': { type: 'string' },
  'due-from': { type: 'string' }, 'due-to': { type: 'string' }, 'all-accessible': { type: 'boolean' },
  participant: { type: 'string', multiple: true },
  page: { type: 'string' }, 'per-page': { type: 'string' }, all: { type: 'boolean' }, 'max-pages': { type: 'string' },
  speaker: { type: 'string' }, start: { type: 'string' }, end: { type: 'string' },
};
const common = ['help', 'account', 'region', 'format', 'output'];
const browserOptions = ['browser', 'session', 'expect-email'];
const allowed = {
  verify: [...common, 'web', ...browserOptions],
  auth: [...common, 'stdin'],
  list: [...common, 'from', 'to', 'title', 'limit'],
  summary: common,
  tasks: [...common, 'meeting', 'contains', 'created-from', 'created-to', 'due-from', 'due-to', 'all-accessible', 'limit'],
  search: [...common, ...browserOptions, 'from', 'to', 'participant', 'page', 'per-page', 'all', 'max-pages'],
  transcript: [...common, ...browserOptions, 'contains', 'speaker', 'start', 'end'],
};
const WEB_COMMANDS = new Set(['search', 'transcript']);

function number(value, name, { min = 0, max = Infinity, integer = false } = {}) {
  if (value.trim() === '') throw new Error(`--${name} requires a number.`);
  const parsed = Number(value);
  if (!Number.isFinite(parsed) || parsed < min || parsed > max || (integer && !Number.isInteger(parsed))) {
    throw new Error(`--${name} must be ${integer ? 'an integer' : 'a number'} between ${min} and ${max}.`);
  }
  return parsed;
}

function email(value, name) {
  if (value.length > 256 || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value)) throw new Error(`--${name} requires a valid email address.`);
  return value;
}

function text(value, name, max = 255) {
  if (!value.trim() || value.length > max || /[\u0000-\u001f\u007f]/.test(value)) {
    throw new Error(`--${name} must be 1–${max} printable characters.`);
  }
  return value;
}

function dateRange(values, fromName, toName) {
  const from = values[fromName] === undefined ? undefined : calendarDate(values[fromName], fromName);
  const to = values[toName] === undefined ? undefined : calendarDate(values[toName], toName);
  if (from && to && from > to) throw new Error(`--${fromName} must not be later than --${toName}.`);
  return [from, to];
}

export function parseCommand(args) {
  const { values, positionals } = parseArgs({ args, options, allowPositionals: true, strict: true });
  const [command, argument, ...extra] = positionals;
  if (values.help || !command) return { help: true };
  if (!allowed[command]) throw new Error(`Unknown command '${command}'. Use --help.`);
  for (const option of Object.keys(values)) {
    if (!allowed[command].includes(option)) throw new Error(`--${option} is not supported by ${command}.`);
  }
  if (extra.length) throw new Error('Too many positional arguments.');
  const needsArgument = ['search', 'transcript', 'summary', 'auth'].includes(command);
  if (needsArgument && !argument) throw new Error(`${command} requires ${command === 'auth' ? "'store'" : 'an argument'}.`);
  if (!needsArgument && argument) throw new Error(`${command} takes no positional argument.`);
  const config = {
    command, argument,
    account: values.account === undefined ? undefined : validateLabel(values.account),
    region: values.region ?? 'us',
    format: values.format ?? 'json',
    output: values.output,
    web: Boolean(values.web) || WEB_COMMANDS.has(command),
    browser: values.browser, session: values.session,
    expectEmail: values['expect-email'] === undefined ? undefined : email(values['expect-email'], 'expect-email'),
  };
  if (!MCP_ENDPOINTS[config.region]) throw new Error('--region must be us or eu.');
  if (!['json', 'text', 'markdown'].includes(config.format)) throw new Error('Use --format json, text, or markdown.');
  if (command === 'auth') {
    if (argument !== 'store' || !values.stdin) throw new Error('Use auth store --stdin --account <label>.');
    if (!config.account) throw new Error('auth store requires --account <label> (for example the account email).');
  }
  if (config.browser && config.session) throw new Error('Use --browser or --session, not both.');
  if (command === 'verify' && !values.web && (config.browser || config.session || config.expectEmail)) {
    throw new Error('MCP tokens do not expose the owner identity; add --web to verify the signed-in account.');
  }
  if (config.browser !== undefined && !/^[\w .:@+-]{1,128}$/.test(config.browser)) throw new Error('--browser must be a bsk instance id or label.');
  if (config.session !== undefined && !/^[\w-]{1,128}$/.test(config.session)) throw new Error('--session must be a bsk session id.');
  if (command === 'summary' || command === 'transcript') config.id = meetingId(argument);
  if (command === 'list') {
    const [from, to] = dateRange(values, 'from', 'to');
    config.args = {
      ...(from && { from_date: from }), ...(to && { to_date: to }),
      ...(values.title !== undefined && { title: text(values.title, 'title') }),
      limit: values.limit === undefined ? 20 : number(values.limit, 'limit', { min: 1, max: 200, integer: true }),
    };
  }
  if (command === 'tasks') {
    const [createdFrom, createdTo] = dateRange(values, 'created-from', 'created-to');
    const [dueFrom, dueTo] = dateRange(values, 'due-from', 'due-to');
    config.args = {
      ...(createdFrom && { created_from: createdFrom }), ...(createdTo && { created_to: createdTo }),
      ...(dueFrom && { due_from: dueFrom }), ...(dueTo && { due_to: dueTo }),
      ...(values.contains !== undefined && { contains: text(values.contains, 'contains') }),
      ...(values.meeting && { meeting_ids: values.meeting.map(meetingId) }),
      user_related_only: !values['all-accessible'],
      limit: values.limit === undefined ? 50 : number(values.limit, 'limit', { min: 1, max: 200, integer: true }),
    };
  }
  if (command === 'search') {
    const [from, to] = dateRange(values, 'from', 'to');
    if (values.all && (values.page || values['per-page'])) throw new Error('--all fetches pages of 50 from page 1; omit --page and --per-page.');
    if (values['max-pages'] && !values.all) throw new Error('--max-pages requires --all.');
    config.search = {
      variables: {
        search: text(argument, 'search'),
        ...(from && { startDate: from }), ...(to && { endDate: to }),
        ...(values.participant && { participants: values.participant.map(value => text(value, 'participant', 128)) }),
        statuses: ['submitted'], orderBy: '-started_at',
      },
      page: values.page === undefined ? 1 : number(values.page, 'page', { min: 1, max: 10_000, integer: true }),
      perPage: values.all ? 50 : values['per-page'] === undefined ? 20 : number(values['per-page'], 'per-page', { min: 1, max: 50, integer: true }),
      maxPages: values.all ? (values['max-pages'] === undefined ? 10 : number(values['max-pages'], 'max-pages', { min: 1, max: 50, integer: true })) : 1,
    };
  }
  if (command === 'transcript') {
    config.selection = {
      ...(values.contains !== undefined && { contains: text(values.contains, 'contains') }),
      ...(values.speaker !== undefined && { speaker: text(values.speaker, 'speaker') }),
      ...(values.start !== undefined && { start: number(values.start, 'start') }),
      ...(values.end !== undefined && { end: number(values.end, 'end') }),
    };
    if (config.selection.start !== undefined && config.selection.end !== undefined && config.selection.start > config.selection.end) {
      throw new Error('--start must not exceed --end.');
    }
  }
  return config;
}

function asList(value, what) {
  if (Array.isArray(value)) return { items: value, note: null };
  // Sembly answers some empty or invalid lookups with a plain message instead of a list.
  if (typeof value === 'string') return { items: [], note: value };
  throw new Error(`Sembly did not return a ${what} list.`);
}

async function signedInAs(web, expectEmail) {
  const data = await web.query('SemblyCliMe', ME_QUERY);
  if (!data.me?.email) throw Object.assign(new Error('The browser profile is not signed in to Sembly. Hand the sign-in to the user, then retry.'), { code: 'not_signed_in' });
  if (expectEmail && data.me.email.toLowerCase() !== expectEmail.toLowerCase()) {
    throw new Error(`The browser is signed in to Sembly as '${data.me.email}', not the expected account '${expectEmail}'.`);
  }
  return { email: data.me.email, name: data.me.fullName ?? null };
}

async function readStdin() {
  if (process.stdin.isTTY) throw new Error('Pipe the token through stdin; do not type it into an echoed terminal.');
  let input = '';
  for await (const chunk of process.stdin) {
    input += chunk.toString();
    if (input.length > 8192) throw new Error('Token input is unexpectedly large.');
  }
  return validateToken(input);
}

async function runMcp(config, mcp) {
  const { command, region } = config;
  if (command === 'list') {
    const { items, note } = asList(await mcp.callTool('list_meetings', config.args), 'meeting');
    return {
      meetings: items.map(meeting => normalizeMcpMeeting(meeting, region)),
      filters: config.args,
      pagination: { returned: items.length, limit: config.args.limit, possibly_truncated: items.length >= config.args.limit,
        ...(note && { note }) },
    };
  }
  if (command === 'tasks') {
    const { items, note } = asList(await mcp.callTool('list_tasks', config.args), 'task');
    return {
      tasks: items.map(task => ({ ...task, meeting_url: meetingUrl(task.meeting_id, region) })),
      filters: config.args,
      pagination: { returned: items.length, limit: config.args.limit, possibly_truncated: items.length >= config.args.limit,
        ...(note && { note }) },
    };
  }
  const value = await mcp.callTool('get_meeting', { meeting_id: config.id });
  if (typeof value === 'string' || !value?.metadata) {
    throw new Error(typeof value === 'string' ? `Sembly: ${value}` : `Meeting ${config.id} returned no details.`);
  }
  return { ...value, metadata: normalizeMcpMeeting(value.metadata, region), url: meetingUrl(config.id, region) };
}

async function runSearch(config, web) {
  const { variables, page, perPage, maxPages } = config.search;
  const meetings = [];
  const seen = new Set();
  let current = page;
  let last = null;
  let fetched = 0;
  for (; fetched < maxPages; fetched++, current++) {
    const data = await web.query('SemblyCliSearch', SEARCH_QUERY, { ...variables, page: current, perPage });
    last = data.meetingsPaginated;
    if (!last || !Array.isArray(last.objects)) throw new Error('Sembly did not return a meeting search page.');
    for (const meeting of last.objects) {
      if (!seen.has(meeting.id)) { seen.add(meeting.id); meetings.push(normalizeSearchMeeting(meeting, config.region)); }
    }
    if (!last.hasNext) { fetched++; break; }
  }
  const complete = last ? !last.hasNext : false;
  return {
    meetings,
    filters: variables,
    pagination: {
      returned: meetings.length, start_page: page, pages_fetched: fetched, per_page: perPage,
      total_pages: last?.pages ?? null, total_matches: last?.numObjects ?? null,
      complete, next_page: complete ? null : page + fetched,
    },
  };
}

export async function main(args = process.argv.slice(2), { stdout = process.stdout, webFactory = createWebClient } = {}) {
  const config = parseCommand(args);
  if (config.help) { stdout.write(HELP); return; }
  const endpoint = MCP_ENDPOINTS[config.region];
  let result;
  if (config.command === 'auth') {
    const token = await readStdin();
    const mcp = createMcpClient(token, { endpoint });
    const server = await mcp.initialize();
    await mcp.callTool('list_meetings', { limit: 1 });
    storeCredential(token, config.account);
    result = { stored: true, account: config.account, source: 'macOS Keychain', service: KEYCHAIN_SERVICE, server };
  } else if (['verify', 'list', 'summary', 'tasks'].includes(config.command)) {
    const credential = resolveCredential(config.account);
    const mcp = createMcpClient(credential.token, { endpoint });
    if (config.command === 'verify') {
      const server = await mcp.initialize();
      const tools = await mcp.listTools();
      const sample = asList(await mcp.callTool('list_meetings', { limit: 1 }), 'meeting');
      result = { mcp: { source: credential.source, account: credential.account, endpoint, server, tools,
        can_list_meetings: true, latest_meeting: sample.items[0]?.started_at ?? null } };
      if (config.web) {
        const web = webFactory({ browser: config.browser ?? process.env.SEMBLY_BSK_BROWSER, session: config.session, region: config.region });
        try { result.web = { signed_in_as: await signedInAs(web, config.expectEmail), bsk_session: web.session }; } finally { web.close(); }
      }
    } else {
      result = await runMcp(config, mcp);
    }
  } else {
    const web = webFactory({ browser: config.browser ?? process.env.SEMBLY_BSK_BROWSER, session: config.session, region: config.region });
    try {
      const account = await signedInAs(web, config.expectEmail);
      if (config.command === 'search') {
        result = { signed_in_as: account, ...await runSearch(config, web) };
      } else {
        const data = await web.query('SemblyCliTranscript', TRANSCRIPT_QUERY, { id: String(config.id) });
        const transcript = normalizeTranscript(data, config.id, config.region);
        const filtered = Object.keys(config.selection).length > 0;
        result = { signed_in_as: account, ...transcript,
          ...(filtered && { sentences: selectSentences(transcript.sentences, config.selection), selection: config.selection,
            total_sentences: transcript.sentences.length }) };
      }
    } finally {
      web.close();
    }
  }
  const content = config.format === 'json' ? JSON.stringify(result, null, 2) + '\n' : renderText(config.command, result, config.format);
  if (config.output) {
    await writeFile(config.output, content, { encoding: 'utf8', flag: 'wx', mode: 0o600 });
    stdout.write(JSON.stringify({ written: config.output, format: config.format }) + '\n');
  } else {
    stdout.write(content);
  }
}

// import.meta.url is always a real path, while argv[1] keeps any symlink used to reach the
// script (a symlinked skills folder). Comparing them unresolved would exit silently.
export function isEntrypoint(moduleUrl) {
  if (!process.argv[1]) return false;
  try {
    return fileURLToPath(moduleUrl) === realpathSync(process.argv[1]);
  } catch {
    return false;
  }
}

if (isEntrypoint(import.meta.url)) {
  main().catch(error => {
    process.stderr.write(JSON.stringify({ error: {
      message: error.message,
      ...(error.code != null ? { code: error.code } : {}),
      ...(error.status != null ? { status: error.status } : {}),
      ...(error.retryAfterSeconds != null ? { retry_after_seconds: error.retryAfterSeconds } : {}),
      ...(error.url ? { url: error.url } : {}),
    } }) + '\n');
    process.exitCode = 1;
  });
}
