"""
PREVIEW ONLY: same Microsoft neural voices through the free Edge read-aloud service (edge-tts).
Unofficial and not for publishing; production uses tts_azure.py with your own Azure key.
Writes the same out/timeline.json format as tts_azure.py.
"""
import asyncio, json, os, subprocess
import edge_tts

FPS, GAP_MS = 30, 250


async def _scene(text, voice, rate, mp3):
    words = []
    comm = edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary")
    with open(mp3, "wb") as f:
        async for ch in comm.stream():
            if ch["type"] == "audio":
                f.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                s = ch["offset"] / 10_000
                words.append({"text": ch["text"], "startMs": round(s), "endMs": round(s + ch["duration"] / 10_000)})
    return words


def main(scenes_path, out_dir, voice, rate):
    scenes = json.load(open(scenes_path, encoding="utf-8"))
    timeline, cursor = [], 0.0
    for i, sc in enumerate(scenes, 1):
        mp3 = os.path.join(out_dir, f"scene_{i:02d}.mp3")
        words = asyncio.run(_scene(sc["text"], voice, rate, mp3))
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                    "csv=p=0", mp3], capture_output=True, text=True).stdout) * 1000
        timeline.append({"id": sc.get("id", i), "audio": os.path.basename(mp3), "visual": "",
                         "onscreen": sc.get("onscreen", ""), "keywords": sc.get("keywords", []),
                         "startMs": round(cursor), "durationMs": round(dur),
                         "startFrame": round(cursor / 1000 * FPS), "durationFrames": round(dur / 1000 * FPS),
                         "words": words})
        cursor += dur + GAP_MS
        print(f"scene {i}: {dur/1000:.1f}s, {len(words)} words (edge preview voice)")
    out = {"fps": FPS, "totalMs": round(cursor), "scenes": timeline}
    json.dump(out, open(os.path.join(out_dir, "timeline.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
