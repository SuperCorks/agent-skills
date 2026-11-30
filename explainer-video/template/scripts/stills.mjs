// Render check stills near the end of every paragraph (half size) and tile them into contact sheets.
//   node scripts/stills.mjs [--comp Video] [--manifest manifest.json] [--at 0.92] [s3 s4 …]
// Output: out/stills/<scene>-<paragraph>.png and out/sheets/sheet-N.png (4 per sheet, read these).
import { bundle } from '@remotion/bundler';
import { renderStill, selectComposition } from '@remotion/renderer';
import { execFileSync } from 'node:child_process';
import { mkdirSync, readFileSync } from 'node:fs';
import path from 'node:path';

const argv = process.argv.slice(2);
const opt = (n, d) => (argv.includes(n) ? argv[argv.indexOf(n) + 1] : d);
const only = argv.filter((a, i) => !a.startsWith('--') && !(i > 0 && argv[i - 1].startsWith('--')));
const comp = opt('--comp', 'Video');
const at = Number(opt('--at', '0.92'));
const manifest = JSON.parse(readFileSync(path.resolve('src', opt('--manifest', 'manifest.json'))));

// Same placement as src/timing.tsx (keep the constants in step).
const FPS = 30, LEAD = 0.5, GAP = 0.55, TAIL = 1.1, SILENT = 4, END_HOLD = 2.5;
let from = 0;
const scenes = manifest.scenes.map((s, k) => {
  let t = s.paragraphs.length ? LEAD : SILENT;
  const placed = s.paragraphs.map((p, i) => { const start = Math.round(t * FPS); t += p.seconds + (i < s.paragraphs.length - 1 ? GAP : 0); return { start, frames: Math.round(p.seconds * FPS) }; });
  if (s.paragraphs.length) t += TAIL;
  if (k === manifest.scenes.length - 1) t += END_HOLD;
  const out = { id: s.id, from, frames: Math.round(t * FPS), placed };
  from += out.frames; return out;
});

const serveUrl = await bundle({ entryPoint: path.resolve('src/index.ts') });
const composition = await selectComposition({ serveUrl, id: comp });
mkdirSync('out/stills', { recursive: true });
mkdirSync('out/sheets', { recursive: true });
const made = [];
for (const s of scenes) {
  if (only.length && !only.includes(s.id)) continue;
  const frames = s.placed.length ? s.placed.map((p) => p.start + Math.round(p.frames * at)) : [s.frames - 5];
  for (const [i, fr] of frames.entries()) {
    const output = `out/stills/${s.id}-${i}.png`;
    await renderStill({ serveUrl, composition, frame: s.from + fr, output, scale: 0.5 });
    made.push(output);
    console.log(output, s.from + fr);
  }
}
for (let k = 0; k < made.length; k += 4) {
  const g = made.slice(k, k + 4);
  while (g.length < 4) g.push(g[g.length - 1]);
  const out = `out/sheets/sheet-${k / 4 + 1}.png`;
  execFileSync('ffmpeg', ['-loglevel', 'error', '-y', ...g.flatMap((x) => ['-i', x]), '-filter_complex', '[0][1]hstack[t];[2][3]hstack[u];[t][u]vstack', out]);
  console.log(out, g.map((x) => path.basename(x)).join(' '));
}
