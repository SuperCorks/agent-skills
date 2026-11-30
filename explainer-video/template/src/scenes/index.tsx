import React from 'react';
import { useCurrentFrame } from 'remotion';
import { defaultManifest, useScene } from '../timing';
import { C, F, Fade, Heading, Pill } from '../ui';

/**
 * Title scene: narrate it (the first line of the script) so the video never opens on silence.
 * Topic pills appear as their keywords are spoken.
 */
export const Title: React.FC = () => {
  const { cue, scene } = useScene();
  const chapters = defaultManifest.scenes.filter((s) => s.index > 0);
  const topics: [string, string][] = []; // e.g. [['how the data flows', 'data flows']]
  return (
    <div style={{ position: 'absolute', left: 140, top: 190 }}>
      <Fade at={4}><div style={{ fontFamily: F.mono, fontSize: 24, color: C.teal, letterSpacing: 3 }}>{scene.title.toUpperCase()}</div></Fade>
      <Fade at={10}><div style={{ fontFamily: F.serif, fontSize: 108, fontWeight: 700, color: C.text, marginTop: 18, lineHeight: 1.05, width: 1500 }}>Replace with the video title</div></Fade>
      <div style={{ display: 'flex', gap: 16, marginTop: 40 }}>
        {topics.map(([t, kw]) => <Fade key={t} at={cue(0, kw)} y={10}><Pill size={26} color={C.gold}>{t}</Pill></Fade>)}
      </div>
      <div style={{ display: 'flex', gap: 14, marginTop: 40, flexWrap: 'wrap', width: 1600 }}>
        {chapters.map((s, i) => (
          <Fade key={s.id} at={30 + i * 5} y={12}>
            <div style={{ fontFamily: F.mono, fontSize: 20, color: s.chapter ? C.text : C.muted, border: `1.5px solid ${C.line}`, borderRadius: 10, padding: '8px 14px', background: C.panel }}>
              {s.chapter ? <span style={{ color: C.teal }}>{s.chapter} </span> : null}{s.title}
            </div>
          </Fade>
        ))}
      </div>
    </div>
  );
};

/**
 * Draft scene for any scene without its own component: the heading, the script's "On screen" note,
 * and the paragraph being spoken as a caption. Lets the whole video render (and be timed) before
 * the real scenes exist.
 */
export const Fallback: React.FC = () => {
  const { scene } = useScene();
  const f = useCurrentFrame();
  const current = scene.placed.reduce((a, p, i) => (f >= p.start ? i : a), 0);
  const para = scene.placed[current];
  return (
    <>
      <Heading at={2} kicker={scene.chapter ? `Chapter ${scene.chapter}` : undefined} title={scene.title} />
      {scene.onScreen && (
        <div style={{ position: 'absolute', left: 96, top: 220, width: 1700, fontFamily: F.mono, fontSize: 22, color: C.gold, lineHeight: 1.5 }}>
          ON SCREEN (draft): {scene.onScreen}
        </div>
      )}
      {para && (
        <div key={current} style={{ position: 'absolute', left: 96, bottom: 110, width: 1700 }}>
          <Fade at={para.start}>
            <div style={{ fontFamily: F.serif, fontSize: 38, color: C.text, lineHeight: 1.4 }}>{para.text}</div>
          </Fade>
        </div>
      )}
    </>
  );
};

/** Map scene ids (s0, s1, …, as written by build-audio.mjs) to components. Unlisted scenes use Fallback. */
export const SCENES: Record<string, React.FC> = {
  s0: Title,
};
