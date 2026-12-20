import React from "react";
import { Composition, continueRender, delayRender, staticFile } from "remotion";
import { Main } from "./Video";

// Load Arabic + Latin fonts before any frame is rendered.
const handle = delayRender("fonts");
Promise.all(
  [
    ["CairoAr", "cairo-arabic-700-normal.woff2", "700"],
    ["CairoAr", "cairo-arabic-900-normal.woff2", "900"],
    ["CairoLa", "cairo-latin-700-normal.woff2", "700"],
    ["CairoLa", "cairo-latin-900-normal.woff2", "900"],
  ].map(async ([family, file, weight]) => {
    const f = new FontFace(family, `url(${staticFile("fonts/" + file)})`, { weight });
    await f.load();
    document.fonts.add(f);
  })
).then(() => continueRender(handle));

export const Root: React.FC = () => (
  <Composition
    id="Main"
    component={Main}
    width={1080}
    height={1920}
    fps={30}
    durationInFrames={300}
    defaultProps={{ fps: 30, totalMs: 10000, brand: "", scenes: [] } as any}
    calculateMetadata={({ props }: any) => ({
      durationInFrames: Math.max(30, Math.round((props.totalMs / 1000) * props.fps)),
      fps: props.fps,
    })}
  />
);
