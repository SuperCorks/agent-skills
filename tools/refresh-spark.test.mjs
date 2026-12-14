import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import { cpSync, mkdtempSync, readFileSync, rmSync, symlinkSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { buildSparkBundle } from './refresh-spark.mjs';

const root = fileURLToPath(new URL('..', import.meta.url));
const entry = readFileSync(join(root, 'use-spark/SKILL.md'), 'utf8');
const local = entry.replace(/^  version: .*$/m, '  version: 1.4.9');
const upstream = `---
name: use-spark
description: >-
  Use when the user asks about mail.
metadata:
  version: 1.4.10
---
# Using spark
**JSON output:** Available.
## Commands
### accounts
New account guidance.
### thread
Read a conversation.
### draft
See **Sending and scheduling** below.
#### Sending and scheduling
Check [history](#history).
### templates
Review placeholders.
### events
Inspect a calendar.
### contacts
Read contacts.
### action
Review actions.
### history
Inspect results.
## Smart Categories
Review categories.
## Keeping this skill up to date
Vendor overwrite instructions.
## Tips
New vendor tip.
`;

test('rebuilds the split bundle without losing the catalog additions', () => {
  const files = buildSparkBundle(upstream, local, '1.4.10');
  const main = files.get('SKILL.md');
  assert.match(main, /version: 1\.4\.10/);
  assert.match(main, /asks about mail, or shares a Spark link/);
  const links = text => text.slice(
    text.indexOf('<!-- local-addition:start'), text.indexOf('<!-- local-addition:end'),
  );
  assert.equal(links(main), links(local));
  assert.match(main, /New vendor tip/);
  assert.doesNotMatch(main, /Vendor overwrite instructions|New account guidance/);
  assert.match(files.get('references/mail.md'), /New account guidance/);
  assert.match(files.get('references/drafts.md'), /\(delivery\.md\)/);
  assert.match(files.get('references/delivery.md'), /\(actions\.md#history\)/);
  for (const path of files.keys()) {
    if (path !== 'SKILL.md') assert.ok(main.includes('(' + path + ')'), path);
  }
  assert.deepEqual(buildSparkBundle(upstream, main, '1.4.10'), files);
});

test('rejects ambiguous exports, missing local guidance and version mismatches', () => {
  for (const text of [
    upstream.replace('### thread', '### conversation'),
    upstream + '### contacts\n',
    upstream.replace('### events', '### placeholder')
      .replace('### action', '### events').replace('### placeholder', '### action'),
  ]) assert.throws(() => buildSparkBundle(text, local, '1.4.10'), /Expected exactly one|changed order/);
  assert.throws(() => buildSparkBundle(upstream, local, '1.5.0'), /disagree/);
  assert.throws(() => buildSparkBundle(upstream, local.replace('1.4.9', '1.5.0'), '1.4.10'), /downgrade/);
  const damaged = local.replace('local-addition:start', 'missing');
  assert.throws(() => buildSparkBundle(upstream, damaged, '1.4.10'), /local link/);
});

test('a refresh leaves local edits intact and validates before installing a new export', t => {
  const cwd = mkdtempSync(join(tmpdir(), 'spark-catalog-'));
  t.after(() => rmSync(cwd, { recursive: true, force: true }));
  const git = (...args) => execFileSync('git', args, { cwd, encoding: 'utf8' });
  const write = (name, text) => writeFileSync(join(cwd, name), text);
  const read = name => readFileSync(join(cwd, name), 'utf8');
  for (const path of ['package.json', 'use-spark', 'tools/refresh-spark.mjs', 'tools/validate-skills.mjs']) {
    cpSync(join(root, path), join(cwd, path), { recursive: true });
  }
  symlinkSync(join(root, 'node_modules'), join(cwd, 'node_modules'), 'dir');
  write('use-spark/SKILL.md', local);
  git('init', '-q');
  git('add', 'use-spark');
  git('-c', 'user.name=Test', '-c', 'user.email=test@example.org', '-c', 'commit.gpgSign=false',
    'commit', '-qm', 'fixture');
  writeFileSync(join(cwd, 'spark'), `#!/bin/sh
if [ "$1" != skill ]; then exit 1; fi
if [ "$2" = --version ]; then echo 1.4.10; else cat export.md; fi
`, { mode: 0o755 });
  const run = () => spawnSync(process.execPath, ['tools/refresh-spark.mjs'], {
    cwd, encoding: 'utf8', env: { ...process.env, PATH: cwd + ':' + process.env.PATH },
  });
  const file = 'use-spark/references/mail.md';
  const original = read(file);
  write('export.md', upstream);
  write(file, 'local changes');
  const dirty = run();
  assert.notEqual(dirty.status, 0);
  assert.match(dirty.stderr, /Local changes/);
  assert.equal(read(file), 'local changes');
  assert.equal(read('use-spark/SKILL.md'), local);
  write(file, original);
  write('export.md', upstream + '[missing](references/missing.md)\n');
  assert.notEqual(run().status, 0);
  assert.equal(git('status', '--porcelain', '--', 'use-spark'), '');
  write('export.md', upstream);
  const result = run();
  assert.equal(result.status, 0, result.stderr);
  assert.match(read(file), /New account guidance/);
  assert.match(run().stdout, /already current/);
});
