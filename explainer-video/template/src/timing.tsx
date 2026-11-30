import React, { createContext, useContext } from 'react';
import manifest from './manifest.json';

// Pacing. LEAD is the pause before a scene's first paragraph, GAP between paragraphs, TAIL after the last one.
export const FPS = 30;
export const LEAD = 0.5;
export const GAP = 0.55;
export const TAIL = 1.1;
export const SILENT_SCENE_SECONDS = 4; // a scene with no narration (avoid at the start: viewers hear silence)
export const END_HOLD = 2.5; // extra time on the last scene for an end card

export type Paragraph = { text: string; file: string; seconds: number };
export type SceneData = { id: string; index: number; title: string; chapter: number | null; onScreen?: string; paragraphs: Paragraph[] };
export type Manifest = { scenes: SceneData[]; estimated?: boolean; voice?: string };
export type Placed = Paragraph & { start: number; frames: number };
export type SceneTiming = SceneData & { from: number; frames: number; placed: Placed[] };

export const defaultManifest = manifest as Manifest;

/** Place every scene and paragraph on the timeline. Keep scripts/stills.mjs in step with this. */
export function layout(m: Manifest = defaultManifest): SceneTiming[] {
  let from = 0;
  return m.scenes.map((s, k) => {
    let t = s.paragraphs.length ? LEAD : SILENT_SCENE_SECONDS;
    const placed = s.paragraphs.map((p, i) => {
      const start = Math.round(t * FPS);
      t += p.seconds + (i < s.paragraphs.length - 1 ? GAP : 0);
      return { ...p, start, frames: Math.round(p.seconds * FPS) };
    });
    if (s.paragraphs.length) t += TAIL;
    if (k === m.scenes.length - 1) t += END_HOLD;
    const frames = Math.round(t * FPS);
    const out = { ...s, from, frames, placed };
    from += frames;
    return out;
  });
}

export const totalFrames = (m?: Manifest) => layout(m).reduce((n, s) => n + s.frames, 0);

const Ctx = createContext<SceneTiming | null>(null);
export const SceneProvider: React.FC<{ scene: SceneTiming; children: React.ReactNode }> = ({ scene, children }) => (
  <Ctx.Provider value={scene}>{children}</Ctx.Provider>
);

/** Timing helpers for the current scene. Frames are relative to the scene's start. */
export function useScene() {
  const scene = useContext(Ctx);
  if (!scene) throw new Error('useScene outside a scene');
  const p = (i: number) => scene.placed[Math.min(i, scene.placed.length - 1)];
  /**
   * The frame at which `keyword` is spoken in paragraph i, estimated from its position in the text.
   * Case-insensitive, first match. Pick keywords that occur once ("eighth" also matches "twenty-eighth").
   */
  const cue = (i: number, keyword?: string, shift = 0) => {
    const para = p(i);
    if (!para) return 0;
    if (!keyword) return para.start + shift;
    const idx = para.text.toLowerCase().indexOf(keyword.toLowerCase());
    if (idx < 0) {
      // eslint-disable-next-line no-console
      console.warn(`[cue] "${keyword}" not found in ${scene.id} paragraph ${i}`);
      return para.start + shift;
    }
    return Math.round(para.start + (idx / para.text.length) * para.frames + shift);
  };
  const end = (i: number) => (p(i) ? p(i).start + p(i).frames : 0);
  return { scene, cue, end, frames: scene.frames, para: p };
}
