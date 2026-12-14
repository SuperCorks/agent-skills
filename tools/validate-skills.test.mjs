import test from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, renameSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const tool = fileURLToPath(new URL('./validate-skills.mjs', import.meta.url));
const manifest = (name, body = 'Review the request.') =>
  `---\nname: ${name}\ndescription: Review a request. Use when the user asks for a review.\n---\nReview the input. ${body}\n`;

function fixture(t) {
  const cwd = mkdtempSync(join(tmpdir(), 'catalog-'));
  t.after(() => rmSync(cwd, { recursive: true, force: true }));
  const git = (...args) => execFileSync('git', args, { cwd });
  const write = (file, text) => {
    mkdirSync(dirname(join(cwd, file)), { recursive: true });
    writeFileSync(join(cwd, file), text);
  };
  const run = (...args) => spawnSync(process.execPath, [tool, ...args], {
    cwd, encoding: 'utf8', env: { ...process.env, GITHUB_STEP_SUMMARY: '' },
  });
  git('init', '-q');
  write('alpha/SKILL.md', manifest('alpha', '[Guide](references/guide.md)'));
  write('alpha/references/guide.md', 'Useful advice');
  write('beta/SKILL.md', manifest('beta'));
  git('add', '.');
  git('-c', 'user.name=Test', '-c', 'user.email=test@example.org', '-c', 'commit.gpgSign=false', 'commit', '-qm', 'fixture');
  return { cwd, git, write, run };
}

test('checks changes to bundles, new skills and names across the catalog', t => {
  const { run, write, git } = fixture(t);
  assert.equal(JSON.parse(run('--changed', '--json').stdout).results.length, 0);
  write('alpha/references/guide.md', 'Updated');
  git('add', 'alpha');
  write('gamma/SKILL.md', manifest('beta'));
  write('docs/example/SKILL.md', 'Not a catalog entry');
  const result = run('--changed', '--json');
  assert.equal(result.status, 1);
  const { results } = JSON.parse(result.stdout);
  assert.deepEqual(results.map(r => r.name), ['alpha', 'gamma']);
  assert.ok(results[1].findings.some(f => f.ruleId === 'duplicate-name'));
  assert.ok(results[1].findings.some(f => f.ruleId === 'name-matches-folder'));
  assert.equal(run('beta').status, 0);
  assert.equal(run('unknown').status, 2);
});

test('sibling warnings never mask missing bundled files', t => {
  const { write, run } = fixture(t);
  const sibling = '[Beta](../beta/SKILL.md)';
  write('alpha/SKILL.md', manifest('alpha', sibling));
  const advisory = run('alpha');
  assert.equal(advisory.status, 0);
  assert.match(advisory.stdout, /warning  broken-links/);
  write('alpha/SKILL.md', manifest('alpha', sibling + '\n[Missing](references/absent.md)'));
  const result = run('--github');
  assert.equal(result.status, 1);
  assert.match(result.stdout, /::error file=alpha\/SKILL.md,line=6,title=broken-links/);
});

test('a deleted or mis-cased manifest cannot silently drop a bundle', t => {
  const { cwd, run, git } = fixture(t);
  renameSync(join(cwd, 'alpha/SKILL.md'), join(cwd, 'alpha/skill.md'));
  git('rm', '--cached', 'alpha/SKILL.md');
  git('add', 'alpha/skill.md');
  assert.match(run('--changed').stdout, /skill-file-name/);
  git('rm', '-f', 'alpha/skill.md');
  assert.match(run('--changed').stdout, /missing-manifest/);
  git('rm', '-r', 'alpha');
  assert.equal(run().status, 0);
});

test('folder mode checks scripts and invalid YAML without printing candidate content', t => {
  const { write, run } = fixture(t);
  write('alpha/SKILL.md', '---\nname: alpha\ndescription: invalid: input\n---\nDo a review.');
  write('alpha/scripts/config.js', 'const apiKey = "fictional_8042209";');
  const result = run('--folder', 'alpha', '--json');
  assert.equal(result.status, 1);
  assert.match(result.stdout, /frontmatter-invalid-yaml/);
  assert.match(result.stdout, /hardcoded-secret/);
  assert.doesNotMatch(result.stdout, /fictional_8042209|invalid: input/);
  const annotations = run('--github');
  assert.equal(annotations.status, 1);
  assert.match(annotations.stdout, /::error file=alpha\/scripts\/config.js,line=1,title=hardcoded-secret/);
  assert.doesNotMatch(annotations.stdout, /fictional_8042209|invalid: input/);
});

test('CI checks every skill but annotates advisory findings only on touched bundles', t => {
  const { write, run } = fixture(t);
  write('alpha/references/guide.md', 'Revised advice.');
  const result = run('--github');
  assert.equal(result.status, 0);
  assert.match(result.stdout, /2 skills checked/);
  assert.match(result.stdout, /::warning file=alpha\/SKILL.md/);
  assert.doesNotMatch(result.stdout, /::warning file=beta\//);
});
