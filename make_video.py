"""
One command: Arabic script text -> finished vertical video (voice + animated graphics + word-synced subtitles).

  python make_video.py script.txt            # Azure voice if AZURE_SPEECH_KEY is set
  python make_video.py script.txt --placeholder   # offline robot voice (layout test only)

Script format (blank line between scenes):
  # عنوان على الشاشة | كلمة1, كلمة2, كلمة3
  نص التعليق الصوتي للمشهد...
"""
import json, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
FPS, GAP_MS = 30, 250


def parse_script(path):
    raw = open(path, encoding="utf-8").read().strip()
    scenes = []
    for i, block in enumerate(re.split(r"\n\s*\n", raw), 1):
        lines = [l.strip() for l in block.strip().splitlines() if l.strip()]
        title, kws = "", []
        if lines and lines[0].startswith("#"):
            head = lines.pop(0).lstrip("#").strip()
            title, _, k = head.partition("|")
            title = title.strip()
            kws = [x.strip() for x in re.split(r"[,،]", k) if x.strip()]
        text = " ".join(lines)
        if not title:
            title = " ".join(text.split()[:3])
        scenes.append({"id": f"s{i:02d}", "text": text, "onscreen": title, "keywords": kws})
    return scenes


def placeholder_tts(scenes, out_dir):
    """Offline robot voice + ESTIMATED word timings. For layout tests only."""
    timeline, cursor = [], 0.0
    for i, sc in enumerate(scenes, 1):
        wav, mp3 = os.path.join(out_dir, f"scene_{i:02d}.wav"), os.path.join(out_dir, f"scene_{i:02d}.mp3")
        subprocess.run(["espeak-ng", "-v", "ar", "-s", "135", "-w", wav, sc["text"]], check=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-ar", "24000", "-ac", "1", mp3], check=True)
        dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", mp3])) * 1000
        words = sc["text"].split()
        weights = [len(w) + 1.5 for w in words]
        t, out = 0.0, []
        for w, wt in zip(words, weights):
            d = dur * wt / sum(weights)
            out.append({"text": w, "startMs": round(t), "endMs": round(t + d)})
            t += d
        timeline.append({**{k: sc[k] for k in ("id", "onscreen", "keywords")}, "audio": os.path.basename(mp3),
                         "startMs": round(cursor), "durationMs": round(dur),
                         "startFrame": round(cursor / 1000 * FPS), "durationFrames": round(dur / 1000 * FPS), "words": out})
        cursor += dur + GAP_MS
    return {"fps": FPS, "totalMs": round(cursor), "scenes": timeline}


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        sys.exit(__doc__)
    script, out_dir = args[0], os.path.join(HERE, "out")
    os.makedirs(out_dir, exist_ok=True)
    scenes = parse_script(script)
    brand = os.getenv("BRAND", "")

    if os.getenv("AZURE_SPEECH_KEY") and "--placeholder" not in sys.argv:
        import tts_azure
        sj = os.path.join(out_dir, "scenes.json")
        json.dump(scenes, open(sj, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        tts_azure.main(sj, out_dir)
        tl = json.load(open(os.path.join(out_dir, "timeline.json"), encoding="utf-8"))
    else:
        print("!! placeholder voice (no AZURE_SPEECH_KEY)")
        tl = placeholder_tts(scenes, out_dir)

    tl["brand"] = brand
    pub = os.path.join(HERE, "public")
    shutil.rmtree(os.path.join(pub, "audio"), ignore_errors=True)
    os.makedirs(os.path.join(pub, "audio"))
    for s in tl["scenes"]:
        shutil.copy(os.path.join(out_dir, s["audio"]), os.path.join(pub, "audio", s["audio"]))
        img = os.path.join(pub, "img", f"{s['id']}.jpg")  # drop a file named <scene id>.jpg to use it as background
        if os.path.exists(img):
            s["image"] = f"{s['id']}.jpg"
    props = os.path.join(out_dir, "props.json")
    json.dump(tl, open(props, "w", encoding="utf-8"), ensure_ascii=False)

    cmd = ["npx", "remotion", "render", "src/index.ts", "Main", os.path.join(out_dir, "video.mp4"), f"--props={props}", "--codec=h264", "--crf=20"]
    if os.getenv("CHROME_PATH"):
        cmd += [f"--browser-executable={os.environ['CHROME_PATH']}", "--gl=swangle"]
    subprocess.run(cmd, cwd=HERE, check=True)
    print("DONE ->", os.path.join(out_dir, "video.mp4"))


if __name__ == "__main__":
    main()
