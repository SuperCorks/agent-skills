// Read-only Sembly web-app GraphQL, run inside a signed-in browser tab through BrowserSkill (bsk).
// The session cookie never leaves the browser: the CLI sends a fixed query document into the
// page, the page performs a same-origin fetch, and only the JSON response comes back.
import { spawnSync } from 'node:child_process';

export const WEB_ORIGINS = {
  us: 'https://webapp.sembly.ai',
  eu: 'https://webapp-eu.sembly.ai',
};
const EXPECT_PAGE = JSON.stringify([{ target: 'body', field: 'exists', equals: true }]);

export class SemblyAuthError extends Error {
  constructor(message, { url = null } = {}) {
    super(message);
    this.name = 'SemblyAuthError';
    this.code = 'not_signed_in';
    this.url = url;
  }
}

export function pageScript(origin, payload) {
  // Values are embedded with JSON.stringify only; no caller text is spliced into code.
  return `(async () => {
  const origin = ${JSON.stringify(origin)};
  const payload = ${JSON.stringify(payload)};
  if (location.origin !== origin) return { sembly_cli: 'wrong_origin', origin: location.origin, path: location.pathname };
  const response = await fetch('/graphql/', { method: 'POST', credentials: 'same-origin', redirect: 'error',
    headers: { 'content-type': 'application/json' }, body: JSON.stringify(payload) });
  let body = null;
  try { body = await response.json(); } catch { body = null; }
  return { status: response.status, body, path: location.pathname };
})()`;
}

function errorMessages(errors) {
  return errors.flatMap(error => error?.messages ?? [error?.message ?? 'GraphQL error']).join('; ');
}

function defaultRun(bin) {
  return args => spawnSync(bin, args, { encoding: 'utf8', timeout: 90_000, maxBuffer: 64 * 1024 * 1024 });
}

export function createWebClient({
  browser, session, region = 'us',
  bin = process.env.SEMBLY_BSK_BIN || 'bsk',
  run = defaultRun(bin),
  pause = milliseconds => Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, milliseconds),
} = {}) {
  const origin = WEB_ORIGINS[region];
  if (!origin) throw new Error(`Unknown Sembly region '${region}'.`);
  if (!browser && !session) {
    throw new Error('Transcript and content search use the signed-in Sembly web app. Pass --browser <bsk instance id or label> for the profile signed in to Sembly, or --session <bsk session id>.');
  }
  const home = `${origin}/notes/home`;
  let state = null;

  function bsk(args) {
    const result = run(args);
    if (result.error?.code === 'ENOENT') throw new Error('The BrowserSkill CLI (bsk) was not found. Install it or set SEMBLY_BSK_BIN.');
    if (result.error) throw new Error(`bsk failed: ${result.error.message}`);
    let parsed = null;
    try { parsed = JSON.parse(result.stdout); } catch { parsed = null; }
    if (result.status !== 0 || !parsed || parsed.ok === false || (parsed.code && parsed.message)) {
      const detail = parsed?.message ?? (result.stderr || result.stdout || '').trim().split('\n')[0];
      throw new Error(`bsk ${args[0]} failed: ${detail || `exit ${result.status}`}${parsed?.hint ? ` (${parsed.hint})` : ''}`);
    }
    return parsed;
  }

  function checkSignedIn(url) {
    if (url && /\/(login|signin|sign-in|signup|auth)\b/i.test(new URL(url, origin).pathname)) {
      throw new SemblyAuthError('The browser profile is not signed in to Sembly. Hand the sign-in to the user, then retry.', { url });
    }
  }

  const TRANSIENT = /synchroni[sz]e|changed|cannot be observed|not ready|navigat/i;

  // Sembly's single-page app redirects while loading, so a fresh view may need a moment.
  function syncContext() {
    let lastError;
    for (let attempt = 0; attempt < 6; attempt++) {
      if (attempt) pause(1000);
      try {
        const synced = bsk(['sync', '--session', state.session, '--json']);
        const context = synced.context_id ?? synced.context;
        if (context) return { context, url: synced.url };
        lastError = new Error('bsk sync did not return a control context.');
      } catch (error) {
        if (!TRANSIENT.test(error.message)) throw error;
        lastError = error;
      }
    }
    throw lastError;
  }

  function open() {
    if (!state) {
      // Start the session explicitly so its ID is known and it can always be stopped.
      if (session) {
        state = { session, context: null, owned: false };
      } else {
        const started = bsk(['session', 'start', '--browser', browser, '--json']);
        if (!started.session_id) throw new Error('bsk session start did not return a session ID.');
        state = { session: started.session_id, context: null, owned: true };
      }
    }
    let view;
    try {
      const opened = bsk(['open', home, '--session', state.session, '--json', '--max-tokens', '200']);
      view = { context: opened.context_id, url: opened.url };
      if (!view.context) view = syncContext();
    } catch (error) {
      if (!TRANSIENT.test(error.message)) throw error;
      view = syncContext();
    }
    state.context = view.context;
    checkSignedIn(view.url);
  }

  function ensure() {
    if (state?.context) return;
    if (session) {
      state = { session, context: null, owned: false };
      try {
        state.context = syncContext().context;
        return;
      } catch { /* fall through and load Sembly in that session */ }
    }
    open();
  }

  function evaluate(script) {
    const result = bsk(['evaluate', script, '--session', state.session, '--context', state.context,
      '--expect', EXPECT_PAGE, '--json', '--timeout', '60s']);
    return result.value;
  }

  return {
    get session() { return state?.session ?? session ?? null; },
    async query(operationName, document, variables = {}) {
      // Only bundled query documents are sent; there is no raw mutation escape hatch.
      if (!/^\s*query\s+[A-Za-z_]\w*/.test(document)) throw new Error('Only read-only GraphQL queries are supported.');
      ensure();
      const script = pageScript(origin, { operationName, query: document, variables });
      let value = evaluate(script);
      if (value?.sembly_cli === 'wrong_origin') {
        open();
        value = evaluate(script);
      }
      if (value?.sembly_cli === 'wrong_origin') throw new Error(`The bsk tab is on ${value.origin}, not ${origin}.`);
      checkSignedIn(value?.path);
      if (value?.status === 401 || value?.status === 403) {
        throw new SemblyAuthError('Sembly rejected the browser session. Hand the sign-in to the user, then retry.');
      }
      const errors = Array.isArray(value?.body?.errors) ? value.body.errors : [];
      if (errors.length) {
        const message = errorMessages(errors);
        if (/\b(unauthori[sz]ed|unauthenticated|not authenticated|authentication required|login required|not logged in|permission denied)\b/i.test(message)) throw new SemblyAuthError(`Sembly: ${message}`);
        throw new Error(`Sembly GraphQL error: ${message}`);
      }
      if (!value?.body?.data || typeof value.body.data !== 'object') {
        throw new Error(`Sembly web app returned no GraphQL data (HTTP ${value?.status ?? 'unknown'}).`);
      }
      return value.body.data;
    },
    close() {
      if (state?.owned) {
        try { bsk(['session', 'stop', state.session, '--json']); } catch { /* best effort */ }
      }
      state = null;
    },
  };
}
