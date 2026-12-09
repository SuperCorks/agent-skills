// Minimal Streamable HTTP MCP client for Sembly's hosted, read-only MCP server.
export const MCP_ENDPOINTS = {
  us: 'https://mcp.sembly.ai/mcp',
  eu: 'https://mcp-eu.sembly.ai/mcp',
};
export const READ_TOOLS = new Set(['list_meetings', 'get_meeting', 'list_tasks']);
const PROTOCOL_VERSION = '2025-06-18';

export class SemblyError extends Error {
  constructor(message, { code = null, status = null, retryAfterSeconds = null } = {}) {
    super(message);
    this.name = 'SemblyError';
    this.code = code;
    this.status = status;
    this.retryAfterSeconds = retryAfterSeconds;
  }
}

export function retryDelay(response, now = Date.now()) {
  const header = response.headers.get('retry-after');
  if (header === null) return null;
  const seconds = /^\d+(\.\d+)?$/.test(header) ? Number(header) : (Date.parse(header) - now) / 1000;
  return Number.isFinite(seconds) ? Math.max(0, Math.ceil(seconds)) : null;
}

// Responses arrive either as JSON or as a server-sent event stream of JSON-RPC messages.
export function parseRpcBody(text, contentType, id) {
  let messages = [];
  if (/text\/event-stream/i.test(contentType ?? '')) {
    for (const block of text.split(/\r?\n\r?\n/)) {
      const data = block.split(/\r?\n/).filter(line => line.startsWith('data:'))
        .map(line => line.slice(5).replace(/^ /, '')).join('\n');
      if (!data) continue;
      try { messages.push(JSON.parse(data)); } catch { /* ignore keep-alive or partial events */ }
    }
  } else {
    try {
      const parsed = JSON.parse(text);
      messages = Array.isArray(parsed) ? parsed : [parsed];
    } catch { return null; }
  }
  return messages.find(message => message && typeof message === 'object' && message.id === id) ?? null;
}

function sseMessage(block, id) {
  const data = block.split(/\r?\n/).filter(line => line.startsWith('data:'))
    .map(line => line.slice(5).replace(/^ /, '')).join('\n');
  if (!data) return null;
  try {
    const message = JSON.parse(data);
    return message && typeof message === 'object' && message.id === id ? message : null;
  } catch { return null; }
}

// Sembly keeps the event stream open after sending the response, so read events as they
// arrive and stop at the matching JSON-RPC message instead of waiting for the stream to end.
export async function readRpcResponse(response, id, { maxBytes = 32 * 1024 * 1024 } = {}) {
  const contentType = response.headers.get('content-type') ?? '';
  if (!/text\/event-stream/i.test(contentType) || !response.body) {
    return parseRpcBody(await response.text(), contentType, id);
  }
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';
  let total = 0;
  try {
    for (;;) {
      const { value, done } = await reader.read();
      if (value) {
        total += value.byteLength;
        if (total > maxBytes) throw new SemblyError('Sembly MCP response exceeded the size limit.');
        buffer += decoder.decode(value, { stream: true });
      }
      if (done) buffer += decoder.decode();
      const blocks = buffer.split(/\r?\n\r?\n/);
      buffer = done ? '' : blocks.pop();
      for (const block of blocks) {
        const message = sseMessage(block, id);
        if (message) return message;
      }
      if (done) return buffer ? sseMessage(buffer, id) : null;
    }
  } finally {
    reader.cancel().catch(() => {});
  }
}

export function toolValue(result) {
  if (result?.structuredContent && 'result' in result.structuredContent) return result.structuredContent.result;
  const text = (result?.content ?? []).filter(part => part?.type === 'text').map(part => part.text).join('\n');
  try { return JSON.parse(text); } catch { return text; }
}

export function createMcpClient(token, {
  endpoint = MCP_ENDPOINTS.us,
  fetchImpl = globalThis.fetch,
  sleep = milliseconds => new Promise(resolve => setTimeout(resolve, milliseconds)),
  now = Date.now,
  maxRetries = 2,
  maxWaitSeconds = 30,
  timeoutMs = 120_000,
} = {}) {
  const redact = value => String(value).replaceAll(token, '[redacted]');
  let nextId = 1;
  let sessionId = null;
  let server = null;

  async function post(message) {
    let waited = 0;
    for (let attempt = 0; ; attempt++) {
      const headers = {
        'Content-Type': 'application/json',
        Accept: 'application/json, text/event-stream',
        Authorization: `Bearer ${token}`,
        'MCP-Protocol-Version': PROTOCOL_VERSION,
      };
      if (sessionId) headers['Mcp-Session-Id'] = sessionId;
      let response;
      try {
        response = await fetchImpl(endpoint, {
          method: 'POST', redirect: 'error', headers, body: JSON.stringify(message),
          signal: AbortSignal.timeout(timeoutMs),
        });
      } catch {
        throw new SemblyError('Sembly MCP request failed or timed out. Check connectivity and retry.');
      }
      if (response.status === 429 || response.status === 503) {
        const delay = retryDelay(response, now());
        if (delay !== null && attempt < maxRetries && waited + Math.max(1, delay) <= maxWaitSeconds) {
          await sleep(Math.max(1, delay) * 1000);
          waited += Math.max(1, delay);
          continue;
        }
        throw new SemblyError(`Sembly MCP is rate limiting or unavailable (HTTP ${response.status}).${delay === null ? ' Retry later.' : ` Retry after ${delay} seconds.`}`, {
          status: response.status, retryAfterSeconds: delay,
        });
      }
      if (response.status === 401 || response.status === 403) {
        throw new SemblyError(`Sembly rejected the MCP token (HTTP ${response.status}). It may be deleted, disabled, regenerated, or MCP access may be off for the workspace.`, { status: response.status });
      }
      const sid = response.headers.get('mcp-session-id');
      if (sid) sessionId = sid;
      return response;
    }
  }

  async function rpc(method, params) {
    const id = nextId++;
    const response = await post({ jsonrpc: '2.0', id, method, params });
    let message;
    try {
      message = await readRpcResponse(response, id);
    } catch (error) {
      if (error instanceof SemblyError) throw error;
      throw new SemblyError('Sembly MCP response failed or timed out while streaming.');
    }
    if (message?.error) {
      throw new SemblyError(redact(message.error.message ?? 'Sembly MCP error'), { code: message.error.code ?? null, status: response.status });
    }
    if (!response.ok || !message || !('result' in message)) {
      throw new SemblyError(`Sembly MCP returned an unreadable response (HTTP ${response.status}).`, { status: response.status });
    }
    return message.result;
  }

  async function initialize() {
    if (server) return server;
    const result = await rpc('initialize', {
      protocolVersion: PROTOCOL_VERSION,
      capabilities: {},
      clientInfo: { name: 'sembly-skill-cli', version: '1.0.0' },
    });
    server = { name: result?.serverInfo?.name ?? null, version: result?.serverInfo?.version ?? null,
      protocol_version: result?.protocolVersion ?? null };
    const notified = await post({ jsonrpc: '2.0', method: 'notifications/initialized' });
    await notified.body?.cancel().catch(() => {});
    return server;
  }

  return {
    initialize,
    async listTools() {
      await initialize();
      const result = await rpc('tools/list', {});
      return (result?.tools ?? []).map(tool => tool.name);
    },
    async callTool(name, args = {}) {
      // Only the server's read-only tools are exposed; there is no raw tool escape hatch.
      if (!READ_TOOLS.has(name)) throw new Error(`Unsupported Sembly MCP tool '${name}'.`);
      await initialize();
      const result = await rpc('tools/call', { name, arguments: args });
      const value = toolValue(result);
      if (result?.isError) {
        throw new SemblyError(redact(typeof value === 'string' ? value : JSON.stringify(value)) || `Sembly MCP tool ${name} failed.`);
      }
      return value;
    },
  };
}
