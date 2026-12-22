"""
CI entrypoint: payload.json (from n8n) -> voice + word timings (Azure SDK) -> optional AI images
(Cloudflare FLUX) -> Remotion render -> out/video.mp4

  python render.py payload.json
Env: AZURE_SPEECH_KEY, AZURE_SPEECH_REGION, CLOUDFLARE_ACCOUNT_ID, CLOUDFLARE_API_TOKEN
"""
import base64, json, os, shutil, subprocess, sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
PUB = os.path.join(HERE, "public")


def flux_image(prompt, dest):
    acc, tok = os.environ.get("CLOUDFLARE_ACCOUNT_ID"), os.environ.get("CLOUDFLARE_API_TOKEN")
    if not (acc and tok):
        return False
    url = f"https://api.cloudflare.com/client/v4/accounts/{acc}/ai/run/@cf/black-forest-labs/flux-1-schnell"
    full = prompt + ", vertical 9:16 composition, clean educational illustration, no text, no letters, no logos"
    req = urllib.request.Request(url, data=json.dumps({"prompt": full, "steps": 6}).encode(),
                                 headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            b64 = json.load(r)["result"]["image"]
        raw = os.path.join(OUT, "tmp_img.jpg")
        open(raw, "wb").write(base64.b64decode(b64))
        # crop/scale to 1080x1920 so the Remotion background fills the frame
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-vf",
                        "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920", dest], check=True)
        return True
    except Exception as e:  # image is optional: fall back to motion graphics
        print(f"!! image failed ({e}); using motion background")
        return False


def main(payload_path):
    p = json.load(open(payload_path, encoding="utf-8"))
    os.makedirs(OUT, exist_ok=True)
    os.environ["AZURE_VOICE"], os.environ["AZURE_RATE"] = p.get("voice", "ar-EG-SalmaNeural"), p.get("rate", "-5%")
    scenes_json = os.path.join(OUT, "scenes.json")
    json.dump(p["scenes"], open(scenes_json, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    if os.getenv("VOICE_MODE") == "placeholder":
        # Preview only: offline robot voice with ESTIMATED word timings. Not for publishing.
        from make_video import placeholder_tts
        tl = placeholder_tts(p["scenes"], OUT)
    elif os.getenv("VOICE_MODE") == "edge":
        import tts_edge
        tts_edge.main(scenes_json, OUT, os.environ["AZURE_VOICE"], os.environ["AZURE_RATE"])
        tl = json.load(open(os.path.join(OUT, "timeline.json"), encoding="utf-8"))
    else:
        import tts_azure
        tts_azure.VOICE, tts_azure.RATE = os.environ["AZURE_VOICE"], os.environ["AZURE_RATE"]
        tts_azure.main(scenes_json, OUT)
        tl = json.load(open(os.path.join(OUT, "timeline.json"), encoding="utf-8"))
    tl["brand"] = p.get("brand", "")

    shutil.rmtree(os.path.join(PUB, "audio"), ignore_errors=True)
    os.makedirs(os.path.join(PUB, "audio"))
    os.makedirs(os.path.join(PUB, "img"), exist_ok=True)
    shutil.rmtree(os.path.join(PUB, "bg"), ignore_errors=True)
    import broll
    os.environ["AI_CLIPS_DIR"] = os.path.join(OUT, "ai_clips")
    if p.get("judge") is False:
        os.environ["JUDGE_OFF"] = "1"
    if p.get("ai_min_score") is not None:
        os.environ["AI_MIN_SCORE"] = str(p["ai_min_score"])
    if p.get("visual_mode"):
        os.environ["VISUAL_MODE"] = str(p["visual_mode"])
    if p.get("ai_video_budget_usd") is not None:
        os.environ["AI_VIDEO_BUDGET_USD"] = str(p["ai_video_budget_usd"])
    import visuals
    broll.whoosh(os.path.join(PUB, "audio", "whoosh.mp3"))
    fps = tl.get("fps", 30)
    by_id = {s["id"]: s for s in p["scenes"]}
    for s in tl["scenes"]:
        shutil.copy(os.path.join(OUT, s["audio"]), os.path.join(PUB, "audio", s["audio"]))
        src = by_id.get(s["id"], {})
        secs = (s["durationFrames"] + 10) / fps
        if src.get("shots"):
            bg = visuals.scene_visuals(str(s["id"]), src["shots"], secs, os.path.join(PUB, "bg"),
                                       os.path.join(OUT, "clips"))
        else:
            bg = broll.scene_broll(str(s["id"]), src.get("broll", []), secs, os.path.join(PUB, "bg"),
                                   os.path.join(OUT, "clips"))
        if bg:
            s["video"] = bg
            continue
        if src.get("image_prompt"):
            name = f"{s['id']}.jpg"
            if flux_image(src["image_prompt"], os.path.join(PUB, "img", name)):
                s["image"] = name

    json.dump({"ai_video_spent_usd": visuals.spent_usd(), "shots": visuals.REPORT},
              open(os.path.join(OUT, "report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("AI video spend (USD):", visuals.spent_usd())
    props = os.path.join(OUT, "props.json")
    json.dump(tl, open(props, "w", encoding="utf-8"), ensure_ascii=False)
    cmd = ["npx", "remotion", "render", "src/index.ts", "Main", os.path.join(OUT, "video.mp4"),
           f"--props={props}", "--codec=h264", "--crf=20"]
    subprocess.run(cmd, cwd=HERE, check=True)
    print("DONE", os.path.join(OUT, "video.mp4"))


if __name__ == "__main__":
    main(sys.argv[1])
