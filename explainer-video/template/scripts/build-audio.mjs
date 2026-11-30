// Voice every narration paragraph of a script and write the timing manifest the video reads.
//
//   node scripts/build-audio.mjs [--script ../script.md] [--manifest manifest.json] [--prefix s]
//                                [--provider speechify|voxtral] [--voice wyatt_32] [--dry-run | --estimate]
//
// Script format: "## N · Title" or "## N · Chapter K: Title" starts scene N; lines starting with "> " are
// narration (a "> " line with nothing else separates paragraphs); "**On screen:** …" describes the picture.
// Anything after "## Editor's notes" is ignored. Each paragraph becomes one clip, cached by a hash of its
// provider, voice and text, so editing one paragraph re-voices only that paragraph.
// --estimate writes a manifest from word counts (2.75 words/s) without voicing, for layout work.
import { createHash } from 'node:crypto';
import { execFileSync, execFile } from 'node:child_process';
import { existsSync, readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const argv = process.argv.slice(2);
const opt = (name, fallback) => (argv.includes(name) ? argv[argv.indexOf(name) + 1] : fallback);
const scriptPath = path.resolve(root, opt('--script', '../script.md'));
const manifestPath = path.join(root, 'src', opt('--manifest', 'manifest.json'));
const prefix = opt('--prefix', 's');
const provider = opt('--provider', 'speechify');
const voice = opt('--voice', provider === 'speechify' ? (process.env.SPEECHIFY_VOICE_ID || 'wyatt_32') : 'casual_male');
const generator = process.env.GENERATE_AUDIO_SCRIPT
  || path.join(process.env.HOME, '.agents/skills/generate-audio/scripts/generate_audio.mjs');

function parse(markdown) {
  const body = markdown.split(/^## Editor's notes/m)[0];
  const scenes = [];
  let current = null;
  let para = [];
  const flush = () => {
    if (current && para.length) current.paragraphs.push(para.join(' ').replace(/\s+/g, ' ').trim());
    para = [];
  };
  for (const line of body.split('\n')) {
    const h = line.match(/^## (\d+) · (.+?)\s*(\(≈.*\))?\s*$/);
    if (h) {
      flush();
      const raw = h[2].trim();
      const ch = raw.match(/^Chapter (\d+): (.+)$/);
      current = { id: `${prefix}${h[1]}`, index: Number(h[1]), title: ch ? ch[2] : raw, chapter: ch ? Number(ch[1]) : null, onScreen: '', paragraphs: [] };
      scenes.push(current);
      continue;
    }
    if (!current) continue;
    const os = line.match(/^\*\*On screen:\*\*\s*(.*)$/);
    if (os) { flush(); current.onScreen = os[1].trim(); continue; }
    if (line.startsWith('>')) {
      const text = line.replace(/^>\s?/, '');
      if (text.trim() === '') flush(); else para.push(text.trim());
    } else flush();
  }
  flush();
  return scenes;
}

const duration = (file) => Number(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', file]).toString().trim());

function voiceOne(text, out) {
  const env = { ...process.env, SPEECHIFY_VOICE_ID: voice };
  const args = [generator, '--provider', provider, '--text', text, '--output', out, '--overwrite', ...(provider === 'voxtral' ? ['--voice', voice] : [])];
  return new Promise((resolve, reject) => {
    execFile('node', args, { env, maxBuffer: 1 << 24 }, (err, stdout, stderr) => {
      if (err) return reject(new Error(`${path.basename(out)}: ${stderr.split('\n').filter(Boolean).slice(-2).join(' ')}`));
      resolve(JSON.parse(stdout.trim().split('\n').pop()));
    });
  });
}

const scenes = parse(readFileSync(scriptPath, 'utf8'));
mkdirSync(path.join(root, 'public', 'audio'), { recursive: true });
const jobs = [];
for (const scene of scenes) {
  scene.clips = scene.paragraphs.map((text, i) => {
    const hash = createHash('sha1').update(`${provider}:${voice}:${text}`).digest('hex').slice(0, 10);
    const file = `audio/${scene.id}-${i}-${hash}.mp3`;
    const abs = path.join(root, 'public', file);
    if (!existsSync(abs)) jobs.push({ text, abs });
    return { text, file, abs };
  });
}
const words = jobs.reduce((n, j) => n + j.text.split(/\s+/).length, 0);
console.log(`${scenes.length} scenes, ${scenes.reduce((n, s) => n + s.clips.length, 0)} paragraphs; ${jobs.length} to voice (${words} words) with ${provider}/${voice}`);
if (argv.includes('--dry-run')) process.exit(0);

const write = (m) => writeFileSync(manifestPath, JSON.stringify(m, null, 2));
const shape = ({ id, index, title, chapter, onScreen }) => ({ id, index, title, chapter, onScreen });

if (argv.includes('--estimate')) {
  write({ voice: 'estimate', estimated: true, scenes: scenes.map((s) => ({ ...shape(s),
    paragraphs: s.clips.map(({ text }) => ({ text, file: '', seconds: Math.round((text.split(/\s+/).length / 2.75) * 10) / 10 })) })) });
  console.log(`wrote estimated ${path.relative(root, manifestPath)}`);
  process.exit(0);
}

let next = 0;
async function worker() {
  while (next < jobs.length) {
    const job = jobs[next++];
    const info = await voiceOne(job.text, job.abs);
    if (info.provider !== provider) throw new Error(`expected ${provider}, got ${info.provider} (${info.fallbackReason})`);
    process.stdout.write('.');
  }
}
await Promise.all([worker(), worker(), worker()]);
if (jobs.length) process.stdout.write('\n');

const manifest = { voice: `${provider}:${voice}`, scenes: scenes.map((s) => ({ ...shape(s),
  paragraphs: s.clips.map(({ text, file, abs }) => ({ text, file, seconds: Math.round(duration(abs) * 1000) / 1000 })) })) };
write(manifest);
const total = manifest.scenes.flatMap((s) => s.paragraphs).reduce((n, p) => n + p.seconds, 0);
console.log(`narration ${Math.round(total)} s; wrote ${path.relative(root, manifestPath)}`);
