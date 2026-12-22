import React from "react";
import {
  AbsoluteFill,
  Audio,
  Img,
  OffthreadVideo,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

type Word = { text: string; startMs: number; endMs: number };
type Scene = {
  id: string | number;
  audio: string;
  onscreen: string;
  keywords: string[];
  image?: string; // optional file in public/img
  video?: string; // optional real footage in public/bg
  startFrame: number;
  durationFrames: number;
  words: Word[];
};

const PALETTES = [
  { bg: "#0b1020", a: "#2563eb", b: "#22d3ee", hi: "#fde047" },
  { bg: "#140a25", a: "#7c3aed", b: "#f472b6", hi: "#67e8f9" },
  { bg: "#071a17", a: "#059669", b: "#fbbf24", hi: "#fde047" },
  { bg: "#1c0b0b", a: "#dc2626", b: "#fb923c", hi: "#fef08a" },
];

const FONT = "'CairoAr','CairoLa',sans-serif";
const GAP_FRAMES = 8;

const Background: React.FC<{ p: typeof PALETTES[0]; image?: string; video?: string; dur: number; idx: number }> = ({ p, image, video, dur, idx }) => {
  const f = useCurrentFrame();
  const t = f / 30;
  const orb = (x: number, y: number, s: number, c: string, ph: number): React.CSSProperties => ({
    position: "absolute",
    left: x + Math.sin(t * 0.7 + ph) * 90,
    top: y + Math.cos(t * 0.5 + ph) * 120,
    width: s,
    height: s,
    borderRadius: "50%",
    background: c,
    filter: "blur(120px)",
    opacity: 0.55,
  });
  // Ken Burns: alternate zoom-in / zoom-out and drift left or right so every shot feels different.
  const zoomIn = idx % 2 === 0;
  const zoom = interpolate(f, [0, dur], zoomIn ? [1.04, 1.22] : [1.22, 1.04]);
  const drift = interpolate(f, [0, dur], idx % 3 === 0 ? [-40, 40] : idx % 3 === 1 ? [40, -40] : [0, 0]);
  const driftY = interpolate(f, [0, dur], zoomIn ? [20, -30] : [-30, 20]);
  return (
    <AbsoluteFill style={{ background: p.bg }}>
      {video ? (
        <>
          <OffthreadVideo
            muted
            src={staticFile("bg/" + video)}
            style={{ width: "100%", height: "100%", objectFit: "cover", transform: `scale(${interpolate(f, [0, dur], [1.0, 1.06])})` }}
          />
          <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(0,0,0,.55), rgba(0,0,0,0) 26%, rgba(0,0,0,0) 60%, rgba(0,0,0,.70))" }} />
        </>
      ) : image ? (
        <>
          <Img
            src={staticFile("img/" + image)}
            style={{ width: "100%", height: "100%", objectFit: "cover", transform: `translate(${drift}px, ${driftY}px) scale(${zoom})` }}
          />
          <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(0,0,0,.50), rgba(0,0,0,.05) 32%, rgba(0,0,0,.10) 55%, rgba(0,0,0,.78))" }} />
        </>
      ) : (
        <>
          <div style={orb(-200, 100, 800, p.a, 0)} />
          <div style={orb(520, 700, 700, p.b, 2)} />
          <div style={orb(-100, 1300, 760, p.a, 4)} />
          <AbsoluteFill
            style={{
              backgroundImage:
                "linear-gradient(rgba(255,255,255,.05) 2px, transparent 2px), linear-gradient(90deg, rgba(255,255,255,.05) 2px, transparent 2px)",
              backgroundSize: "90px 90px",
              backgroundPosition: `0px ${(f * 0.6) % 90}px`,
              maskImage: "radial-gradient(circle at 50% 45%, black 20%, transparent 75%)",
              WebkitMaskImage: "radial-gradient(circle at 50% 45%, black 20%, transparent 75%)",
            }}
          />
        </>
      )}
    </AbsoluteFill>
  );
};

const Headline: React.FC<{ text: string; p: typeof PALETTES[0] }> = ({ text, p }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const words = text.split(/\s+/).filter(Boolean);
  const bar = spring({ frame: f - 14, fps, config: { damping: 200 } });
  return (
    <div style={{ position: "absolute", top: 230, left: 70, right: 70, direction: "rtl", textAlign: "center" }}>
      <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "center", gap: "0 26px" }}>
        {words.map((w, i) => {
          const s = spring({ frame: f - i * 5, fps, config: { damping: 14, stiffness: 120 } });
          return (
            <span
              key={i}
              style={{
                fontFamily: FONT,
                fontWeight: 900,
                fontSize: 128,
                lineHeight: 1.25,
                color: "white",
                display: "inline-block",
                opacity: s,
                transform: `translateY(${(1 - s) * 70}px) scale(${0.8 + 0.2 * s})`,
                textShadow: "0 8px 40px rgba(0,0,0,.55)",
              }}
            >
              {w}
            </span>
          );
        })}
      </div>
      <div
        style={{
          margin: "26px auto 0",
          height: 12,
          width: 360 * bar,
          borderRadius: 6,
          background: `linear-gradient(90deg, ${p.b}, ${p.hi})`,
        }}
      />
    </div>
  );
};

const Keywords: React.FC<{ items: string[]; p: typeof PALETTES[0] }> = ({ items, p }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  if (!items.length) return null;
  return (
    <div
      style={{
        position: "absolute",
        top: 500,
        left: 80,
        right: 80,
        direction: "rtl",
        display: "flex",
        flexDirection: "row",
        flexWrap: "wrap",
        justifyContent: "center",
        gap: 18,
        alignItems: "center",
      }}
    >
      {items.slice(0, 4).map((k, i) => {
        const s = spring({ frame: f - 30 - i * 14, fps, config: { damping: 15, stiffness: 110 } });
        return (
          <div
            key={i}
            style={{
              fontFamily: FONT,
              fontWeight: 700,
              fontSize: 44,
              color: "white",
              padding: "12px 36px",
              borderRadius: 100,
              background: "rgba(255,255,255,.10)",
              border: `3px solid ${i % 2 ? p.b : p.hi}`,
              backdropFilter: "blur(10px)",
              opacity: s,
              transform: `translateX(${(1 - s) * 260 * (i % 2 ? -1 : 1)}px)`,
            }}
          >
            <span style={{ color: i % 2 ? p.b : p.hi, marginLeft: 20 }}>●</span>
            {k}
          </div>
        );
      })}
    </div>
  );
};

const Captions: React.FC<{ words: Word[]; p: typeof PALETTES[0] }> = ({ words, p }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const ms = (f / fps) * 1000;
  const CHUNK = 3;
  const chunks: Word[][] = [];
  for (let i = 0; i < words.length; i += CHUNK) chunks.push(words.slice(i, i + CHUNK));
  let idx = chunks.findIndex((c, i) => ms < (chunks[i + 1]?.[0].startMs ?? Infinity));
  if (idx < 0) idx = chunks.length - 1;
  const chunk = chunks[idx];
  if (!chunk) return null;
  const pop = spring({ frame: f - Math.round((chunk[0].startMs / 1000) * fps), fps, config: { damping: 18, stiffness: 200 } });
  return (
    <div style={{ position: "absolute", left: 50, right: 50, bottom: 250, direction: "rtl", display: "flex", justifyContent: "center" }}>
      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          justifyContent: "center",
          gap: "0 36px",
          padding: "30px 44px",
          borderRadius: 48,
          background: "rgba(0,0,0,.55)",
          backdropFilter: "blur(14px)",
          transform: `scale(${0.92 + 0.08 * pop})`,
          opacity: Math.min(1, pop * 1.4),
        }}
      >
        {chunk.map((w, i) => {
          const active = ms >= w.startMs && ms < w.endMs + 60;
          const past = ms >= w.endMs + 60;
          return (
            <span
              key={i}
              style={{
                fontFamily: FONT,
                fontWeight: 900,
                fontSize: 80,
                lineHeight: 1.5,
                color: active ? p.hi : past ? "white" : "rgba(255,255,255,.55)",
                transform: active ? "scale(1.06)" : "scale(1)",
                display: "inline-block",
                textShadow: active ? `0 0 40px ${p.hi}88` : "none",
              }}
            >
              {w.text}
            </span>
          );
        })}
      </div>
    </div>
  );
};

const SceneView: React.FC<{ scene: Scene; index: number; brand: string }> = ({ scene, index, brand }) => {
  const f = useCurrentFrame();
  const total = scene.durationFrames + GAP_FRAMES;
  const p = PALETTES[index % PALETTES.length];
  const fade = interpolate(f, [0, 4, total - 3, total], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <AbsoluteFill style={{ opacity: fade }}>
      <Background p={p} image={scene.image} video={scene.video} dur={total} idx={index} />
      <Headline text={scene.onscreen} p={p} />
      <Keywords items={scene.keywords || []} p={p} />
      <Captions words={scene.words} p={p} />
      {brand ? (
        <div style={{ position: "absolute", bottom: 120, width: "100%", textAlign: "center", fontFamily: FONT, fontWeight: 700, fontSize: 44, color: "rgba(255,255,255,.7)", direction: "rtl" }}>
          {brand}
        </div>
      ) : null}
      <Audio src={staticFile("audio/" + scene.audio)} />
      {index > 0 ? <Audio src={staticFile("audio/whoosh.mp3")} volume={0.35} /> : null}
    </AbsoluteFill>
  );
};

export const Main: React.FC<{ scenes: Scene[]; brand: string; totalMs: number; fps: number }> = ({ scenes, brand, totalMs, fps }) => {
  const f = useCurrentFrame();
  const total = Math.round((totalMs / 1000) * fps);
  return (
    <AbsoluteFill style={{ background: "black" }}>
      {scenes.map((s, i) => (
        <Sequence key={String(s.id)} from={s.startFrame} durationInFrames={s.durationFrames + GAP_FRAMES}>
          <SceneView scene={s} index={i} brand={brand} />
        </Sequence>
      ))}
      <div style={{ position: "absolute", top: 90, left: 70, right: 70, height: 10, borderRadius: 5, background: "rgba(255,255,255,.18)", direction: "rtl" }}>
        <div style={{ height: "100%", width: `${(f / Math.max(1, total)) * 100}%`, borderRadius: 5, background: "white", marginLeft: "auto" }} />
      </div>
    </AbsoluteFill>
  );
};
