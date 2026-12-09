import { spawnSync } from 'node:child_process';

export const KEYCHAIN_SERVICE = 'Sembly MCP Token';

export function validateLabel(label) {
  if (typeof label !== 'string' || !/^[A-Za-z0-9][A-Za-z0-9._@+-]{0,127}$/.test(label)) {
    throw new Error('Account labels must be 1–128 letters, digits, or . _ @ + - characters.');
  }
  return label;
}

export function validateToken(value) {
  const token = value?.trim();
  if (!token || token.length > 4096 || /\s/.test(token) || /[\u0000-\u001f\u007f]/.test(token)) {
    throw new Error('The Sembly MCP token is missing or contains whitespace/control characters.');
  }
  return token;
}

function security(args, run) {
  return run('/usr/bin/security', args, { encoding: 'utf8', timeout: 30_000 });
}

// Without --account: SEMBLY_MCP_TOKEN, then the first Keychain entry for the service.
// With --account: only that Keychain account, never the environment.
export function resolveCredential(label, { env = process.env, platform = process.platform, run = spawnSync } = {}) {
  if (label !== undefined) validateLabel(label);
  if (label === undefined && env.SEMBLY_MCP_TOKEN) {
    return { token: validateToken(env.SEMBLY_MCP_TOKEN), source: 'SEMBLY_MCP_TOKEN', account: null };
  }
  if (platform === 'darwin') {
    let account = label;
    if (account === undefined) {
      const found = security(['find-generic-password', '-s', KEYCHAIN_SERVICE], run);
      account = found.status === 0 ? found.stdout.match(/"acct"<blob>="([^"]*)"/)?.[1] : undefined;
    }
    if (account !== undefined) {
      const result = security(['find-generic-password', '-s', KEYCHAIN_SERVICE, '-a', account, '-w'], run);
      if (result.status === 0 && result.stdout.trim()) {
        return { token: validateToken(result.stdout), source: 'macOS Keychain', account };
      }
    }
  }
  throw new Error(label === undefined
    ? 'No Sembly MCP token found. Set SEMBLY_MCP_TOKEN or store one with auth store --stdin --account <label>.'
    : `No Sembly MCP token stored for account '${label}'. Store it with auth store --stdin --account ${label}.`);
}

export function storeCredential(token, label, { platform = process.platform, run = spawnSync } = {}) {
  validateLabel(label);
  token = validateToken(token);
  if (platform !== 'darwin') {
    throw new Error('Keychain storage requires macOS. Use SEMBLY_MCP_TOKEN on other systems.');
  }
  const quote = value => `"${value.replaceAll('\\', '\\\\').replaceAll('"', '\\"')}"`;
  // Interactive security reads the secret from stdin; it never appears in argv.
  const command = `add-generic-password -U -s ${quote(KEYCHAIN_SERVICE)} -a ${quote(label)} -w ${quote(token)}\n`;
  const write = run('/usr/bin/security', ['-i'], { input: command, encoding: 'utf8', timeout: 30_000 });
  // security -i may exit successfully even if an individual command fails.
  const read = security(['find-generic-password', '-s', KEYCHAIN_SERVICE, '-a', label, '-w'], run);
  if (write.error || write.status !== 0 || read.status !== 0 || read.stdout.trim() !== token) {
    throw new Error('Could not store and verify the Sembly token in macOS Keychain.');
  }
}
