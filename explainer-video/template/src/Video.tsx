import React from 'react';
import { AbsoluteFill, Audio, Sequence, staticFile, useCurrentFrame, interpolate } from 'remotion';
import { layout, Manifest, SceneProvider, SceneTiming, defaultManifest } from './timing';
import { Backdrop, C, F } from './ui';
import { SCENES, Fallback } from './scenes';

/** Chapter tag (top right) and a progress bar with a tick per scene. */
export const Chrome: React.FC<{ all: SceneTiming[]; scene: SceneTiming }> = ({ all, scene }) => {
  const f = useCurrentFrame();
  const total = all.reduce((n, s) => n + s.frames, 0);
  const now = scene.from + f;
  const tagIn = interpolate(f, [0, 15], [0, 1], { extrapolateRight: 'clamp' });
  return (
    <>
      {scene.index > 0 && (
        <div style={{ position: 'absolute', right: 64, top: 52, opacity: tagIn, fontFamily: F.mono, fontSize: 19, color: C.muted, textAlign: 'right' }}>
          {scene.chapter ? <span style={{ color: C.teal }}>Chapter {scene.chapter} · </span> : null}{scene.title}
        </div>
      )}
      <div style={{ position: 'absolute', left: 64, right: 64, bottom: 34, height: 4, background: '#1b2c3b', borderRadius: 2 }}>
        <div style={{ width: `${(now / total) * 100}%`, height: '100%', background: C.teal, borderRadius: 2 }} />
        {all.slice(1).map((s) => (
          <div key={s.id} style={{ position: 'absolute', left: `${(s.from / total) * 100}%`, top: -5, width: 2, height: 14, background: s.from <= now ? C.teal : '#33495d' }} />
        ))}
      </div>
    </>
  );
};

/** Plays every scene in order with its voice clips. Scenes without a component in SCENES use the caption fallback. */
export const Video: React.FC<{ manifest?: Manifest; scenes?: Record<string, React.FC> }> = ({ manifest = defaultManifest, scenes = SCENES }) => {
  const all = layout(manifest);
  return (
    <AbsoluteFill style={{ background: C.bg }}>
      {all.map((scene) => {
        const Comp = scenes[scene.id] ?? Fallback;
        return (
          <Sequence key={scene.id} from={scene.from} durationInFrames={scene.frames} name={`${scene.id} ${scene.title}`}>
            <SceneProvider scene={scene}>
              <Backdrop />
              <Comp />
              <Chrome all={all} scene={scene} />
              {!manifest.estimated && scene.placed.map((p, i) => (
                <Sequence key={i} from={p.start} durationInFrames={p.frames + 6} name={`voice ${i}`}>
                  <Audio src={staticFile(p.file)} />
                </Sequence>
              ))}
            </SceneProvider>
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};
