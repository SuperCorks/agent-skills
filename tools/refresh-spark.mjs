import { execFileSync } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, renameSync, rmSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('..', import.meta.url));
const skill = join(root, 'use-spark');
const read = path => readFileSync(path, 'utf8');

// Boundaries in the vendor export. Each range ends at the next heading in this list.
const sections = [
  ['mail', '### accounts'],
  ['threads', '### thread'],
  ['drafts', '### draft'],
  ['delivery', '#### Sending and scheduling'],
  ['collaboration', '### templates'],
  ['calendar', '### events'],
  ['directory', '### contacts'],
  ['actions', '### action'],
  ['workflows', '## Smart Categories'],
];

function unique(text, pattern, label) {
  const matches = [...text.matchAll(pattern)];
  if (matches.length !== 1) throw new Error('Expected exactly one ' + label + '. Review the Spark export.');
  return matches[0];
}

function version(text) {
  if (!text.startsWith('---\nname: use-spark\n')) throw new Error('Expected the use-spark export.');
  return unique(text, /^metadata:\n  version: (\d+\.\d+\.\d+)$/gm, 'Spark version')[1];
}

function contents(body) {
  if (body.split('\n').length <= 100) return body;
  const headings = [...body.matchAll(/^#{2,4} (.+)$/gm)].map(m => m[1]);
  if (headings.length < 2) return body;
  const links = headings.map(h => `- [${h}](#${h.toLowerCase().replaceAll(' ', '-')})`);
  return '## Contents\n\n' + links.join('\n') + '\n\n' + body;
}

export function buildSparkBundle(source, current, expectedVersion) {
  source = source.replaceAll('\r\n', '\n');
  if (version(source) !== expectedVersion) throw new Error('Spark export and CLI version disagree.');
  if (expectedVersion.localeCompare(version(current), 'en', { numeric: true }) < 0) {
    throw new Error('Refusing to downgrade the catalog skill.');
  }
  const localLinks = unique(current, /^<!-- local-addition:start[^\n]*\n[\s\S]*?^<!-- local-addition:end -->$/gm,
    'local link section')[0];
  const description = unique(current, /, or shares a Spark link\n  \([^\n]+\)\.(?=\nmetadata:)/g,
    'link description')[0];
  const localGuide = unique(current, /^## Workflow references\n[\s\S]*?(?=^## Tips$)/gm,
    'catalog workflow guide')[0];
  const boundaries = [...sections.map(([, heading]) => heading), '## Keeping this skill up to date', '## Tips'];
  const offsets = boundaries.map(heading => unique(source, new RegExp('^' + heading + '$', 'gm'), heading).index);
  if (offsets.some((start, i) => i && start <= offsets[i - 1])) throw new Error('Spark sections changed order.');

  const intro = source.slice(0, offsets[0]);
  const end = unique(intro, /\.(?=\nmetadata:)/g, 'description ending').index;
  const json = unique(intro, /^\*\*JSON output:\*\*/gm, 'JSON output section').index;
  const entry = intro.slice(0, end) + description + intro.slice(end + 1, json)
    + localLinks + '\n\n' + intro.slice(json) + localGuide + source.slice(offsets.at(-1));
  const files = new Map();
  for (const [i, [name]] of sections.entries()) {
    let body = source.slice(offsets[i], offsets[i + 1]).trimEnd()
      .replace('See **Sending and scheduling** below.', 'See [Sending and scheduling](delivery.md).')
      .replace('[history](#history)', '[history](actions.md#history)');
    if (name === 'drafts') {
      body = body.replace(/^\*\*Drafting context/m, '#### Personalization\n\n$&')
        .replace(/^\*\*Threading is critical/m, '#### Replies and sharing\n\n$&')
        .replace(/^\*\*Deleting a draft is final/m, '#### Deleting drafts\n\n$&');
    }
    files.set('references/' + name + '.md', contents(body) + '\n');
  }
  files.set('SKILL.md', entry);
  return files;
}

function refresh() {
  const git = (...args) => execFileSync('git', args, { cwd: root, encoding: 'utf8' });
  const spark = (...args) => execFileSync('spark', ['skill', ...args], { encoding: 'utf8' });
  const current = read(join(skill, 'SKILL.md'));
  const files = buildSparkBundle(spark(), current, spark('--version').trim());
  const changed = [...files].filter(([path, text]) => {
    const file = join(skill, path);
    return !existsSync(file) || read(file) !== text;
  });
  if (!changed.length) return console.log('Spark bundle already current.');

  // Validate the whole candidate before touching the working tree.
  const temp = mkdtempSync(join(root, '.spark-refresh-'));
  try {
    const candidate = join(temp, 'use-spark');
    mkdirSync(join(candidate, 'references'), { recursive: true });
    for (const [path, text] of files) writeFileSync(join(candidate, path), text);
    writeFileSync(join(candidate, 'UPSTREAM.md'), read(join(skill, 'UPSTREAM.md')));
    execFileSync(process.execPath, [join(root, 'tools/validate-skills.mjs'), '--folder', candidate], {
      cwd: root, stdio: 'inherit',
    });
    if (git('status', '--porcelain', '--untracked-files=all', '--', 'use-spark/').trim()) {
      throw new Error('Local changes in use-spark/. Review them before refreshing.');
    }
    // Keep each replacement on the same filesystem and install the entry file last.
    mkdirSync(join(skill, 'references'), { recursive: true });
    for (const [path] of changed) renameSync(join(candidate, path), join(skill, path));
    console.log('Updated ' + changed.length + ' files. Review git diff -- use-spark/.');
  } finally {
    rmSync(temp, { recursive: true, force: true });
  }
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try {
    refresh();
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
}
