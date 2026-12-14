import test from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, renameSync, rmSync, symlinkSync, writeFileSync } from 'node:fs';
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

test('links between bundled guides block CI at the source line until repaired', t => {
  const { run, write, git } = fixture(t);
  write('alpha/references/guide.md', '[Details](steps/details.md)');
  write('alpha/references/steps/details.md', [
    '[Back](../guide.md#start)',
    '[Other skill](../../../beta/SKILL.md)',
    '[Proof](../private-proof.md#details)',
  ].join('\n'));
  const result = run('--changed', '--json');
  assert.equal(result.status, 1);
  assert.doesNotMatch(result.stdout, /private-proof/);
  const { results, failed } = JSON.parse(result.stdout);
  assert.equal(failed, 1);
  assert.deepEqual(results[0].findings.filter(f => f.ruleId === 'broken-links')
    .map(f => [f.level, f.file, f.line]), [
    ['warning', 'references/steps/details.md', 2],
    ['error', 'references/steps/details.md', 3],
  ]);
  const annotations = run('--github');
  assert.equal(annotations.status, 1);
  assert.match(annotations.stdout, /::error file=alpha\/references\/steps\/details.md,line=3,title=broken-links/);
  assert.doesNotMatch(annotations.stdout, /private-proof/);
  write('alpha/references/private-proof.md', '[Entry](../SKILL.md)');
  assert.equal(run('alpha').status, 0);
  git('add', 'alpha');
  git('rm', '-f', 'alpha/references/private-proof.md');
  assert.equal(run('--changed').status, 1);
});

test('guide examples and remote links are ignored while real relative targets resolve', t => {
  const { write, run } = fixture(t);
  write('alpha/references/guide.md', [
    '`[placeholder](link)` and `![demo](chart.png)`',
    '~~~markdown', '[template](permalink)', '~~~',
    '```bash', 'echo "![chart](chart.png)"', '```',
    '<!-- [comment](missing.md) -->',
    '', '    [indented example](missing.md)', '',
    '[Web](https://example.org/) [contact](mailto:info@example.org) <info@example.org> [anchor](#here)',
    '[Site](/docs) [CDN](//example.org/logo) [Directory](../assets/)',
    '[Space](<../assets/a b.png>) ![Image](../assets/a%20b.png?raw=1#top "Caption")',
    '[Version](../assets/v\\(1\\).png)',
    '[Go][guide]', '', '[guide]: ./guide.md',
  ].join('\n'));
  write('alpha/assets/a b.png', 'fixture');
  write('alpha/assets/v(1).png', 'fixture');
  const result = run('--folder', 'alpha', '--json');
  assert.equal(result.status, 0, result.stdout);
  assert.doesNotMatch(result.stdout, /broken-links/);
});

test('folder checks find missing images and reference definitions without following symlinks', t => {
  const { cwd, write, run } = fixture(t);
  write('alpha/guides/deep/other.markdown', '![Image](absent.png)\n\n[Read][doc]\n\n[doc]: local.md');
  symlinkSync(join(cwd, 'beta/SKILL.md'), join(cwd, 'alpha/guides/deep/local.md'));
  const result = run('--folder', 'alpha', '--json');
  assert.equal(result.status, 1);
  const { results } = JSON.parse(result.stdout);
  assert.deepEqual(results[0].findings.filter(f => f.level === 'error').map(f => [f.file, f.line]), [
    ['guides/deep/other.markdown', 1],
    ['guides/deep/other.markdown', 5],
  ]);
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
