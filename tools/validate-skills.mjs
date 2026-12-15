import { execFileSync } from 'node:child_process';
import { appendFileSync, lstatSync, readFileSync, readdirSync } from 'node:fs';
import { basename, join, posix, resolve } from 'node:path';
import { parseArgs } from 'node:util';
import { parser } from '@lezer/markdown';
import { getRule, skillNameOf, validateSkill } from '@skillland/validator';

const manifest = /^[^./][^/]*\/skill\.md$/i;
const isSkill = path => manifest.test(path) && !path.startsWith('node_modules/');
const root = path => path.split('/')[0];
const git = (...args) => execFileSync('git', args, { encoding: 'utf8' }).split('\0').filter(Boolean);

// Catalog checks use Git's file set, including new contributions but excluding
// ignored local credentials, caches and installed dependencies.
function catalog({ changed, github, base = 'HEAD' }, requested) {
  const previous = git('ls-tree', '-rz', '--name-only', base).filter(isSkill);
  const untracked = git('ls-files', '-zo', '--exclude-standard');
  const paths = [...git('ls-files', '-z'), ...untracked];
  const folders = new Map();
  for (const path of paths) {
    if (!path.includes('/') || !lstatSync(path, { throwIfNoEntry: false })?.isFile()) continue;
    const folder = root(path);
    if (!folders.has(folder)) folders.set(folder, []);
    folders.get(folder).push(path.slice(folder.length + 1));
  }

  // A deleted manifest must not make a surviving skill silently disappear.
  const names = new Set([...previous, ...paths.filter(isSkill)].map(root));
  const skills = [...names].filter(name => folders.has(name)).sort().map(name => ({
    name, dir: name, paths: folders.get(name),
  }));
  if (!skills.length) throw new Error('No skill folders found in this checkout.');
  const touched = changed || github
    ? new Set([...git('diff', '--no-renames', '--name-only', '-z', base, '--'), ...untracked].map(root))
    : undefined;
  if (changed) requested = skills.filter(s => touched.has(s.name)).map(s => s.name);
  for (const name of requested) {
    if (!skills.some(s => s.name === name)) throw new Error('Unknown skill folder: ' + name);
  }
  return { skills, selected: changed || requested.length ? new Set(requested) : names, touched };
}

// External candidates (including Arena) need no Git checkout. Never follow
// bundled symlinks or run any candidate code.
function walk(dir, prefix = '') {
  const paths = [];
  for (const entry of readdirSync(join(dir, prefix), { withFileTypes: true })) {
    if (['.git', 'node_modules'].includes(entry.name)) continue;
    const path = prefix + entry.name;
    if (entry.isDirectory()) paths.push(...walk(dir, path + '/'));
    if (entry.isFile()) paths.push(path);
  }
  return paths;
}

function readBundle({ dir, paths, fileName }) {
  const files = Object.create(null);
  for (const path of paths) {
    if (path === fileName) continue;
    const file = join(dir, path);
    // Match the pinned CLI's text formats and per-file byte limit.
    const text = /\.(md|mdx|markdown|txt|ya?ml|json|py|sh|bash|zsh|js|mjs|cjs|ts|ps1|rb)$/i.test(path);
    files[path] = text && lstatSync(file).size <= 200_000 ? readFileSync(file, 'utf8') : '';
  }
  return files;
}

const missingLink = 'Restore the missing bundled file or fix its link';
const siblingLink = 'Check sibling dependencies for selective installs';

function relativeTarget(file, url) {
  // Lezer returns source text, including angle brackets and escaped punctuation.
  const path = url.replace(/^<(.*)>$/, '$1').replace(/\\([\x21-\x2f\x3a-\x40\x5b-\x60\x7b-\x7e])/g, '$1')
    .split(/[?#]/, 1)[0];
  if (!path || /^(?:[a-z][a-z\d+.-]*:|\/)/i.test(path)) return;
  let decoded;
  try {
    decoded = decodeURIComponent(path);
  } catch {
    decoded = path; // A literal percent can be part of a filename.
  }
  return posix.join(posix.dirname(file), decoded).replace(/\/$/, '');
}

// Skillland checks outgoing links in SKILL.md. Scan the rest of the bundle
// once per file, including unlinked guides. Never open a link destination.
function bundledLinks({ files, fileName }) {
  const targets = new Set([fileName, '.']);
  for (const file of Object.keys(files)) {
    targets.add(file);
    for (let dir = posix.dirname(file); dir !== '.'; dir = posix.dirname(dir)) targets.add(dir);
  }
  const findings = [];
  for (const [file, text] of Object.entries(files)) {
    if (!/\.(md|mdx|markdown)$/i.test(file) || !text.includes(']')) continue;
    let line = 1, offset = 0;
    parser.parse(text).iterate({
      enter(node) {
        if (node.name === 'Autolink') return false;
        if (node.name !== 'URL') return;
        const target = relativeTarget(file, text.slice(node.from, node.to));
        if (!target || targets.has(target)) return;
        const sibling = target === '..' || target.startsWith('../');
        for (; offset < node.from; offset++) {
          if (text[offset] === '\n') line++;
        }
        findings.push({
          ruleId: 'broken-links', level: sibling ? 'warning' : 'error', file, line,
          title: sibling ? siblingLink : missingLink,
        });
      },
    });
  }
  return findings;
}

function inspect(skill, others) {
  const { name, skillMd, fileName } = skill;
  if (!fileName) {
    return { name, findings: [{ ruleId: 'missing-manifest', level: 'error', title: 'Restore SKILL.md or remove the entire skill folder' }] };
  }
  const input = { folderName: name, fileName, skillMd, files: readBundle(skill), otherSkills: others };
  const report = validateSkill(input);
  const findings = report.findings.map(({ ruleId, severity, line, message }) => {
    // Bundled file locations are embedded in messages that can also contain private excerpts.
    const location = message.match(/ in `([^`]+)`, line (\d+)$/);
    const finding = { ruleId, level: severity, line, title: getRule(ruleId).problem };
    if (location && Object.hasOwn(input.files, location[1])) {
      finding.file = location[1];
      finding.line = Number(location[2]);
    }
    return finding;
  });

  // Skillland reports only the first missing target. Recheck without sibling
  // references so a legitimate dependency cannot mask a missing bundled file.
  const link = findings.find(f => f.ruleId === 'broken-links');
  if (link) {
    const localOnly = skillMd.replace(/\]\((?:\.\/)*\.\.\//g, '](#');
    const missing = localOnly === skillMd ? link : validateSkill({ ...input, skillMd: localOnly })
      .findings.find(f => f.ruleId === 'broken-links');
    if (missing) {
      Object.assign(link, { level: 'error', line: missing.line, title: missingLink });
    } else {
      link.title = siblingLink;
    }
  }
  findings.push(...bundledLinks(input));
  return { name, fileName, score: report.score, grade: report.grade, findings };
}

function run() {
  const { values, positionals } = parseArgs({
    allowPositionals: true,
    options: {
      changed: { type: 'boolean' }, base: { type: 'string' }, folder: { type: 'string' },
      json: { type: 'boolean' }, github: { type: 'boolean' },
    },
  });
  if ((values.folder && (positionals.length || values.changed || values.base)) ||
      (values.changed && positionals.length) || (values.json && values.github)) {
    throw new Error('Choose one input (skill names, --changed or --folder PATH) and one output format.');
  }
  let selection;
  if (values.folder !== undefined) {
    if (!values.folder) throw new Error('Specify a skill folder.');
    const dir = resolve(values.folder);
    const name = basename(dir);
    selection = { skills: [{ dir, name, paths: walk(dir) }], selected: new Set([name]) };
  } else {
    selection = catalog(values, positionals);
  }
  const { skills, selected } = selection;
  const names = skills.map(skill => {
    skill.fileName = skill.paths.find(p => p === 'SKILL.md') ?? skill.paths.find(p => /^skill\.md$/i.test(p));
    skill.skillMd = skill.fileName ? readFileSync(join(skill.dir, skill.fileName), 'utf8') : '';
    return { name: skillNameOf(skill.skillMd) || skill.name, path: skill.name };
  });
  const results = skills.filter(s => selected.has(s.name)).map(s => inspect(s, names.filter(n => n.path !== s.name)));
  const failed = results.filter(s => s.findings.some(f => f.level === 'error')).length;
  const version = JSON.parse(readFileSync(new URL('../node_modules/@skillland/validator/package.json', import.meta.url))).version;
  if (values.json) console.log(JSON.stringify({ version, failed, results }));
  else print(results, failed, values.github, version, selection.touched);
  return failed ? 1 : 0;
}

function print(results, failed, github, version, touched) {
  const escape = s => s.replaceAll('%', '%25').replaceAll('\r', '%0D').replaceAll('\n', '%0A')
    .replaceAll(':', '%3A').replaceAll(',', '%2C');
  for (const skill of results) {
    for (const { level, line, ruleId, title, file: bundleFile } of skill.findings) {
      const file = skill.name + '/' + (bundleFile ?? skill.fileName ?? 'SKILL.md');
      if (github) {
        if (level !== 'error' && !(level === 'warning' && (!touched || touched.has(skill.name)))) continue;
        console.log(`::${level} file=${escape(file)},line=${line || 1},title=${ruleId}::${title}`);
      } else {
        console.log(`${file}:${line || 1}  ${level}  ${ruleId}  ${title}`);
      }
    }
  }
  const summary = `Skillland ${version} · ${results.length} skills checked · ${failed} failed`;
  console.log(summary);
  if (github && process.env.GITHUB_STEP_SUMMARY) appendFileSync(process.env.GITHUB_STEP_SUMMARY, summary + '\n');
}

try {
  process.exitCode = run();
} catch (error) {
  console.error(error.message);
  process.exitCode = 2;
}
