import React from 'react';
import { AbsoluteFill, Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig, Easing } from 'remotion';
import { evolvePath, getPointAtLength, getLength } from '@remotion/paths';

export const C = {
  bg: '#0a141d', bg2: '#0e1b27', panel: '#122333', panel2: '#183049', line: '#2a4660', text: '#eaf0f4', muted: '#8ea3b5',
  dim: '#5b7287', teal: '#33c4a4', sm: '#2cc2b0', af: '#f2853f', fd: '#8b9bb0', gold: '#eabf55', red: '#f06b5c',
  blue: '#64aefc', violet: '#a98cfb', green: '#5fd38d',
};
export const F = {
  serif: 'Charter, "Iowan Old Style", Georgia, serif',
  sans: '-apple-system, "SF Pro Text", "Helvetica Neue", Helvetica, sans-serif',
  mono: '"SF Mono", Menlo, Monaco, monospace',
};

/** 0→1 spring that starts at `start` (scene frames). */
export function useIn(start: number, frames = 20) {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  return spring({ frame: f - start, fps, config: { damping: 200 }, durationInFrames: frames });
}
/** Linear-ish 0→1 between two frames, eased. */
export function useRamp(a: number, b: number) {
  const f = useCurrentFrame();
  return interpolate(f, [a, Math.max(a + 1, b)], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.cubic) });
}
export function useBetween(a: number, b: number) {
  const f = useCurrentFrame();
  return f >= a && f < b;
}

export const Fade: React.FC<{ at: number; out?: number; y?: number; x?: number; scale?: boolean; style?: React.CSSProperties; children: React.ReactNode }> = ({ at, out, y = 18, x = 0, scale, style, children }) => {
  const f = useCurrentFrame();
  const a = useIn(at);
  const o = out !== undefined ? interpolate(f, [out, out + 12], [1, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }) : 1;
  return (
    <div style={{ opacity: a * o, transform: `translate(${(1 - a) * x}px, ${(1 - a) * y}px) scale(${scale ? 0.94 + a * 0.06 : 1})`, ...style }}>
      {children}
    </div>
  );
};

export const Box: React.FC<{
  x: number; y: number; w: number; h: number; at: number; title: string; sub?: string; color?: string; hot?: [number, number] | null;
  dimAfter?: number; mono?: boolean; children?: React.ReactNode; out?: number; align?: 'center' | 'left';
}> = ({ x, y, w, h, at, title, sub, color = C.teal, hot, dimAfter, mono, children, out, align = 'center' }) => {
  const f = useCurrentFrame();
  const a = useIn(at);
  const glow = hot ? interpolate(f, [hot[0], hot[0] + 10, hot[1] - 10, hot[1]], [0, 1, 1, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }) : 0;
  const dim = dimAfter !== undefined ? interpolate(f, [dimAfter, dimAfter + 12], [1, 0.35], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }) : 1;
  const o = out !== undefined ? interpolate(f, [out, out + 12], [1, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }) : 1;
  return (
    <div style={{
      position: 'absolute', left: x, top: y, width: w, height: h, opacity: a * dim * o, transform: `scale(${0.92 + a * 0.08})`,
      background: `linear-gradient(180deg, ${C.panel2}, ${C.panel})`, borderRadius: 18, border: `2px solid ${color}`,
      boxShadow: `0 0 ${10 + glow * 40}px ${glow * 6}px ${color}${glow > 0.05 ? '66' : '00'}, 0 12px 30px #0006`,
      display: 'flex', flexDirection: 'column', alignItems: align === 'center' ? 'center' : 'flex-start', justifyContent: 'center',
      padding: '10px 18px', boxSizing: 'border-box', textAlign: align,
    }}>
      <div style={{ fontFamily: mono ? F.mono : F.sans, fontWeight: 700, fontSize: mono ? 24 : 28, color: C.text, letterSpacing: mono ? 0 : 0.2 }}>{title}</div>
      {sub && <div style={{ fontFamily: F.mono, fontSize: 17, color: color, marginTop: 6, lineHeight: 1.35 }}>{sub}</div>}
      {children}
    </div>
  );
};

export const Arrow: React.FC<{
  d: string; at: number; color?: string; width?: number; flow?: boolean; flowFrom?: number; dots?: number; speed?: number; dash?: boolean; head?: boolean; out?: number;
}> = ({ d, at, color = C.muted, width = 3, flow, flowFrom, dots = 3, speed = 50, dash, head = true, out }) => {
  const f = useCurrentFrame();
  const p = useRamp(at, at + 18);
  const o = out !== undefined ? interpolate(f, [out, out + 12], [1, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }) : 1;
  const ev = evolvePath(p, d);
  const len = getLength(d);
  const end = getPointAtLength(d, len) ?? { x: 0, y: 0 };
  const before = getPointAtLength(d, Math.max(0, len - 8)) ?? end;
  const ang = Math.atan2(end.y - before.y, end.x - before.x);
  const showFlow = flow && f >= (flowFrom ?? at + 18);
  return (
    <svg style={{ position: 'absolute', left: 0, top: 0, width: 1920, height: 1080, overflow: 'visible', opacity: o, pointerEvents: 'none' }}>
      <path d={d} fill="none" stroke={color} strokeWidth={width} strokeLinecap="round" strokeDasharray={dash ? '8 10' : ev.strokeDasharray} strokeDashoffset={dash ? -f : ev.strokeDashoffset} opacity={dash ? p : 1} />
      {head && p > 0.98 && (
        <polygon points="0,-8 16,0 0,8" fill={color} transform={`translate(${end.x - Math.cos(ang) * 12},${end.y - Math.sin(ang) * 12}) rotate(${(ang * 180) / Math.PI})`} />
      )}
      {showFlow && Array.from({ length: dots }).map((_, i) => {
        const t = (((f - (flowFrom ?? at)) / speed + i / dots) % 1 + 1) % 1;
        const pt = getPointAtLength(d, t * len) ?? end;
        return <circle key={i} cx={pt.x} cy={pt.y} r={6} fill={color} opacity={Math.sin(t * Math.PI)} />;
      })}
    </svg>
  );
};

export type Tok = string | { t: string; c?: string; hl?: number; b?: boolean };
/** A code panel whose lines appear one by one; tokens with `hl` light up from that frame. */
export const Code: React.FC<{ x: number; y: number; w: number; at: number; lines: Tok[][]; title?: string; size?: number; rate?: number; out?: number; color?: string }> = ({ x, y, w, at, lines, title, size = 22, rate = 3, out, color = C.line }) => {
  const f = useCurrentFrame();
  const a = useIn(at);
  const o = out !== undefined ? interpolate(f, [out, out + 12], [1, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }) : 1;
  return (
    <div style={{ position: 'absolute', left: x, top: y, width: w, opacity: a * o, transform: `translateY(${(1 - a) * 20}px)`, background: '#08111a', border: `1.5px solid ${color}`, borderRadius: 14, boxShadow: '0 16px 40px #0008', overflow: 'hidden' }}>
      {title && <div style={{ fontFamily: F.mono, fontSize: 17, color: C.muted, padding: '10px 18px', borderBottom: `1px solid ${C.line}`, background: '#0d1925' }}>{title}</div>}
      <div style={{ padding: '14px 18px', fontFamily: F.mono, fontSize: size, lineHeight: 1.5, color: '#c9d6e0', whiteSpace: 'pre' }}>
        {lines.map((line, i) => {
          const show = f >= at + i * rate;
          return (
            <div key={i} style={{ opacity: show ? 1 : 0, minHeight: size * 1.5 }}>
              {line.map((tok, j) => {
                if (typeof tok === 'string') return <span key={j}>{tok}</span>;
                const lit = tok.hl !== undefined && f >= tok.hl;
                const k = tok.hl !== undefined ? interpolate(f, [tok.hl, tok.hl + 8], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }) : 0;
                return (
                  <span key={j} style={{ color: tok.c ?? (lit ? C.text : undefined), fontWeight: tok.b || lit ? 700 : 400, background: lit ? `rgba(234,191,85,${0.22 * k})` : undefined, borderRadius: 4, boxShadow: lit ? `0 0 0 2px rgba(234,191,85,${0.55 * k})` : undefined }}>{tok.t}</span>
                );
              })}
            </div>
          );
        })}
      </div>
    </div>
  );
};

export const Pill: React.FC<{ children: React.ReactNode; color?: string; solid?: boolean; size?: number; style?: React.CSSProperties }> = ({ children, color = C.teal, solid, size = 20, style }) => (
  <span style={{ display: 'inline-block', fontFamily: F.mono, fontSize: size, padding: '6px 14px', borderRadius: 999, border: `1.5px solid ${color}`, color: solid ? C.bg : color, background: solid ? color : `${color}1a`, whiteSpace: 'nowrap', ...style }}>{children}</span>
);

export const Label: React.FC<{ x: number; y: number; at: number; children: React.ReactNode; size?: number; color?: string; w?: number; align?: 'left' | 'center' | 'right'; mono?: boolean; out?: number; serif?: boolean }> = ({ x, y, at, children, size = 24, color = C.muted, w, align = 'left', mono, out, serif }) => (
  <div style={{ position: 'absolute', left: x, top: y, width: w, textAlign: align }}>
    <Fade at={at} out={out}>
      <div style={{ fontFamily: mono ? F.mono : serif ? F.serif : F.sans, fontSize: size, color, lineHeight: 1.35 }}>{children}</div>
    </Fade>
  </div>
);

export const Counter: React.FC<{ at: number; to: number; dur?: number; fmt?: (n: number) => string }> = ({ at, to, dur = 40, fmt }) => {
  const p = useRamp(at, at + dur);
  const n = Math.round(to * p);
  return <span>{fmt ? fmt(n) : n.toLocaleString('en-US')}</span>;
};

/** A screenshot in a browser window, panned from y0 to y1 (fractions of the scrollable height). */
export const Browser: React.FC<{ src: string; url: string; x: number; y: number; w: number; h: number; at: number; out?: number; pan?: [number, number, number, number]; note?: string; zoom?: [number, number, number, number] }> = ({ src, url, x, y, w, h, at, out, pan, note, zoom }) => {
  const f = useCurrentFrame();
  const a = useIn(at, 24);
  const o = out !== undefined ? interpolate(f, [out, out + 14], [1, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }) : 1;
  const py = pan ? interpolate(f, [pan[0], pan[1]], [pan[2], pan[3]], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.cubic) }) : 0;
  const z = zoom ? interpolate(f, [zoom[0], zoom[1]], [zoom[2], zoom[3]], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.cubic) }) : 1;
  return (
    <div style={{ position: 'absolute', left: x, top: y, width: w, height: h, opacity: a * o, transform: `translateY(${(1 - a) * 30}px) scale(${0.97 + 0.03 * a})`, borderRadius: 16, overflow: 'hidden', border: `1.5px solid ${C.line}`, boxShadow: '0 30px 70px #000a', background: '#fff' }}>
      <div style={{ height: 44, background: '#1c2b38', display: 'flex', alignItems: 'center', gap: 10, padding: '0 16px' }}>
        {['#f0605a', '#f4be4f', '#5fcd64'].map((c) => <div key={c} style={{ width: 13, height: 13, borderRadius: 7, background: c }} />)}
        <div style={{ marginLeft: 16, flex: 1, background: '#0f1a24', color: '#b8c7d3', fontFamily: F.mono, fontSize: 17, padding: '5px 14px', borderRadius: 8, whiteSpace: 'nowrap', overflow: 'hidden' }}>{url}</div>
        {note && <div style={{ fontFamily: F.mono, fontSize: 15, color: C.gold }}>{note}</div>}
      </div>
      <div style={{ position: 'relative', width: '100%', height: h - 44, overflow: 'hidden' }}>
        <Img src={staticFile(src)} style={{ position: 'absolute', left: 0, top: 0, width: '100%', transform: `translateY(-${py}%) scale(${z})`, transformOrigin: 'top left' }} />
      </div>
    </div>
  );
};

export const Phone: React.FC<{ src: string; x: number; y: number; h: number; at: number; out?: number; pan?: [number, number, number, number]; caption?: string }> = ({ src, x, y, h, at, out, pan, caption }) => {
  const f = useCurrentFrame();
  const a = useIn(at, 24);
  const o = out !== undefined ? interpolate(f, [out, out + 14], [1, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }) : 1;
  const w = h * 0.47;
  const py = pan ? interpolate(f, [pan[0], pan[1]], [pan[2], pan[3]], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.cubic) }) : 0;
  return (
    <div style={{ position: 'absolute', left: x, top: y, opacity: a * o, transform: `translateY(${(1 - a) * 40}px)` }}>
      <div style={{ width: w, height: h, borderRadius: 46, background: '#05090d', padding: 12, boxSizing: 'border-box', boxShadow: '0 30px 70px #000b', border: `2px solid ${C.line}` }}>
        <div style={{ position: 'relative', width: '100%', height: '100%', borderRadius: 36, overflow: 'hidden', background: '#f7f4ee' }}>
          <Img src={staticFile(src)} style={{ position: 'absolute', left: 0, top: 0, width: '100%', transform: `translateY(-${py}px)` }} />
        </div>
      </div>
      {caption && <div style={{ fontFamily: F.mono, fontSize: 18, color: C.muted, textAlign: 'center', marginTop: 14, width: w }}>{caption}</div>}
    </div>
  );
};

export const Backdrop: React.FC = () => (
  <AbsoluteFill style={{ background: `radial-gradient(ellipse at 30% 0%, #13283a 0%, ${C.bg} 60%)` }}>
    <svg width={1920} height={1080} style={{ position: 'absolute', opacity: 0.18 }}>
      <defs>
        <pattern id="grid" width="48" height="48" patternUnits="userSpaceOnUse">
          <path d="M 48 0 L 0 0 0 48" fill="none" stroke="#2a4660" strokeWidth="1" />
        </pattern>
      </defs>
      <rect width="1920" height="1080" fill="url(#grid)" />
    </svg>
  </AbsoluteFill>
);

export const Heading: React.FC<{ at?: number; kicker?: string; title: string; x?: number; y?: number; size?: number }> = ({ at = 0, kicker, title, x = 96, y = 64, size = 54 }) => (
  <div style={{ position: 'absolute', left: x, top: y }}>
    <Fade at={at}>
      {kicker && <div style={{ fontFamily: F.mono, fontSize: 20, color: C.teal, letterSpacing: 2, textTransform: 'uppercase', marginBottom: 8 }}>{kicker}</div>}
      <div style={{ fontFamily: F.serif, fontSize: size, color: C.text, fontWeight: 700 }}>{title}</div>
    </Fade>
  </div>
);
