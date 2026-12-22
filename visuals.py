"""
Shot-level visuals with an automatic judge.

Each scene carries a shot list. A shot says literally what the viewer must SEE while the line is
spoken ("show_en"), plus short stock-search queries. For every shot:

  1. Stock footage (Pixabay, free): collect candidates, let a vision model (Cloudflare Workers AI,
     free daily allowance) score each candidate's thumbnail against "show_en" from 0 to 10.
     Use the best one if it scores >= STOCK_MIN.
  2. AI video (fal.ai Kling 2.5 Turbo image-to-video, PAID, only when FAL_API_KEY is set and the
     budget allows): FLUX key frame (free) -> 5 s clip. The judge checks a middle frame; one retry.
  3. AI still (FLUX, free) with a slow camera push, as the last resort.

All shots get the same documentary grade. Output: public/bg/<scene>.mp4 and a per-shot report
(source, score, what the judge saw) so a human can see at a glance why each shot was chosen.
"""
import base64, json, os, re, subprocess, time, urllib.error, urllib.parse, urllib.request

PIXABAY_KEY = os.environ.get("PIXABAY_API_KEY", "").strip()
CF_ACC = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip()
CF_TOK = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()
FAL_KEY = os.environ.get("FAL_API_KEY", "").strip()
FAL_MODEL = os.environ.get("FAL_VIDEO_MODEL", "fal-ai/kling-video/v2.5-turbo/standard/image-to-video")
FAL_CLIP_USD = float(os.environ.get("FAL_CLIP_USD", "0.21"))        # 5 s clip on the default model
AI_BUDGET_USD = float(os.environ.get("AI_VIDEO_BUDGET_USD", "0"))   # 0 = never spend
STOCK_MIN = int(os.environ.get("STOCK_MIN_SCORE", "6"))
AI_MIN = int(os.environ.get("AI_MIN_SCORE", "6"))
JUDGE_MODEL = "@cf/meta/llama-4-scout-17b-16e-instruct"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
GRADE = ("eq=contrast=1.10:saturation=0.92:gamma=0.97,"
         "colorbalance=rs=-0.04:bs=0.06:rh=0.06:bh=-0.05,"
         "vignette=PI/5,noise=alls=6:allf=t")
BAD_TAGS = ("green screen", "greenscreen", "chroma", "blue screen", "animation", "cartoon",
            "3d", "render", "loop", "abstract", "toy")

_search_cache, _used, _spent, _judge_off = {}, set(), [0.0], [False]
REPORT = []


# ---------------------------------------------------------------- helpers
def _get(url, timeout=60, headers=None):
    req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def _post_json(url, body, headers, timeout=120):
    req = urllib.request.Request(url, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", "User-Agent": UA, **headers})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def _ff(*args):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True)


def _frame_jpeg(video, at):
    return subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", f"{at:.2f}", "-i", video, "-frames:v", "1",
                           "-vf", "scale=512:-2", "-f", "image2", "-c:v", "mjpeg", "-"],
                          capture_output=True).stdout


# ---------------------------------------------------------------- CLIP ranker (free, local, unlimited)
_clip = {}


def clip_sim(jpeg, text):
    """Cosine similarity between an image and a description with open-source CLIP on the runner.
    Typical values: ~0.20 unrelated, ~0.27 right subject, ~0.31+ close match."""
    if not jpeg:
        return None
    try:
        import io, torch, open_clip
        from PIL import Image
        if not _clip:
            m, _, pre = open_clip.create_model_and_transforms("ViT-B-32", pretrained="laion2b_s34b_b79k")
            _clip.update(model=m.eval(), pre=pre, tok=open_clip.get_tokenizer("ViT-B-32"))
        img = _clip["pre"](Image.open(io.BytesIO(jpeg)).convert("RGB")).unsqueeze(0)
        with torch.no_grad():
            a = _clip["model"].encode_image(img)
            b = _clip["model"].encode_text(_clip["tok"]([text]))
            a, b = a / a.norm(dim=-1, keepdim=True), b / b.norm(dim=-1, keepdim=True)
            return float((a @ b.T)[0, 0])
    except Exception as e:
        print(f"!! clip failed: {e}")
        return None


CLIP_MIN = float(os.environ.get("CLIP_MIN_SIM", "0.26"))


def clip_score(sim):
    """Map CLIP similarity to the same 0-10 scale as the vision judge (rough calibration)."""
    return None if sim is None else max(0, min(10, round((sim - 0.18) / 0.015)))


# ---------------------------------------------------------------- vision judge (Cloudflare free allowance)
def judge(jpeg, show_en):
    """Score 0-10 how literally the image shows the requested shot. Returns (score, what_it_sees)."""
    if not (CF_ACC and CF_TOK and jpeg) or _judge_off[0] or os.environ.get("JUDGE_OFF"):
        return None, "judge unavailable"
    url = f"https://api.cloudflare.com/client/v4/accounts/{CF_ACC}/ai/v1/chat/completions"
    prompt = ("You check stock footage for a science explainer video.\n"
              f"Required shot: {show_en}\n"
              "Look at the image. Score 0-10 how literally it shows the required shot: the same main "
              "subject AND the same action or detail. 0 = unrelated, 3 = same general topic only "
              "(e.g. any airplane when a wing detail is required), 6 = right subject, close enough, "
              "9-10 = exactly this shot. Give 0 if the image has a green/blue screen, visible text, "
              "watermark, or is a cartoon.\n"
              'Answer ONLY JSON: {"sees": "<5-10 words>", "score": <int>}')
    body = {"model": JUDGE_MODEL, "max_tokens": 80, "temperature": 0,
            "messages": [{"role": "user", "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(jpeg).decode()}}]}]}
    try:
        r = _post_json(url, body, {"Authorization": f"Bearer {CF_TOK}"}, timeout=60)
        txt = r["choices"][0]["message"]["content"]
        m = re.search(r"\{.*\}", txt, re.S)
        d = json.loads(m.group(0)) if m else {}
        return int(d.get("score", 0)), str(d.get("sees", ""))[:80]
    except urllib.error.HTTPError as e:
        body = e.read()[:300]
        print(f"!! judge failed: {e.code} {body!r}")
        if e.code in (429,) or b"daily" in body.lower() or b"4006" in body:
            _judge_off[0] = True  # free allowance used up: stop calling for this run
        return None, "judge error"
    except Exception as e:
        print(f"!! judge failed: {e}")
        return None, "judge error"


def rate(jpeg, text):
    """Vision judge when available, CLIP otherwise."""
    score, sees = judge(jpeg, text)
    if score is not None:
        return score, sees
    sim = clip_sim(jpeg, text)
    return clip_score(sim), (f"clip sim {sim:.3f}" if sim is not None else "unrated")


# ---------------------------------------------------------------- 1) stock
def _pixabay(q):
    if q in _search_cache:
        return _search_cache[q]
    url = "https://pixabay.com/api/videos/?" + urllib.parse.urlencode(
        {"key": PIXABAY_KEY, "q": q, "per_page": 20, "safesearch": "true", "order": "popular"})
    try:
        hits = json.loads(_get(url, 30, {"Accept": "application/json"})).get("hits", [])
    except Exception as e:
        print(f"!! pixabay search failed for {q!r}: {e}")
        hits = []
    hits = [h for h in hits if not any(b in h.get("tags", "").lower() for b in BAD_TAGS)]
    _search_cache[q] = hits
    return hits


def _thumb(h):
    for k in ("medium", "small", "large", "tiny"):
        t = (h["videos"].get(k) or {}).get("thumbnail")
        if t:
            try:
                return _get(t, 30)
            except Exception:
                pass
    return b""


def _best_stock(shot, need_sec, per_shot=10):
    cands = []
    for q in shot.get("queries", []):
        for h in _pixabay(q):
            if h["id"] in _used or h.get("duration", 0) < need_sec + 0.6:
                continue
            if h["id"] not in [c["id"] for c in cands]:
                cands.append(h)
        if len(cands) >= per_shot * 2:
            break
    # rank every candidate with CLIP (free), then let the vision model confirm only the top one
    ranked = []
    for h in cands[:per_shot]:
        jpg = _thumb(h)
        sim = clip_sim(jpg, shot["show_en"])
        ranked.append((sim if sim is not None else 0.0, jpg, h))
    ranked.sort(key=lambda r: r[0], reverse=True)
    if not ranked:
        return None
    sim, jpg, h = ranked[0]
    vscore, sees = judge(jpg, shot["show_en"])
    cscore = clip_score(sim)
    score = vscore if vscore is not None else (cscore if cscore is not None else 5)
    print(f"      clip top {h['id']}: sim={sim:.3f} (score {cscore}) vision={vscore}")
    best = (score, sees if vscore is not None else f"clip sim {sim:.3f}", h)
    return best


def _stock_clip(h, need_sec, dest_dir):
    v = h["videos"]
    f = next(((v.get(k) or {}) for k in ("large", "medium") if (v.get(k) or {}).get("url")
              and (v.get(k) or {}).get("size", 0) < 120_000_000), None)
    src = os.path.join(dest_dir, f"px_{h['id']}.mp4")
    if not os.path.exists(src):
        open(src, "wb").write(_get(f["url"], 240))
    start = max(0.0, min(1.0, h.get("duration", 0) - need_sec - 0.3))
    return src, start


# ---------------------------------------------------------------- 2) AI video (paid, opt-in)
def _flux(prompt, dest):
    url = f"https://api.cloudflare.com/client/v4/accounts/{CF_ACC}/ai/run/@cf/black-forest-labs/flux-1-schnell"
    full = (prompt + ", photorealistic documentary film still, natural cinematic lighting, shallow depth of "
            "field, vertical 9:16 composition, no text, no letters, no logos, no watermark")
    try:
        r = _post_json(url, {"prompt": full, "steps": 8}, {"Authorization": f"Bearer {CF_TOK}"})
    except urllib.error.HTTPError as e:
        print(f"!! flux failed: {e.code} {e.read()[:300]!r}")
        return None
    except Exception as e:
        print(f"!! flux failed: {e}")
        return None
    raw = dest + ".raw.jpg"
    open(raw, "wb").write(base64.b64decode(r["result"]["image"]))
    _ff("-i", raw, "-vf", "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920", dest)
    return dest


FAL_IMAGE_MODEL = os.environ.get("FAL_IMAGE_MODEL", "fal-ai/flux-pro/v1.1-ultra")
FAL_IMAGE_USD = float(os.environ.get("FAL_IMAGE_USD", "0.06"))


def _fal_keyframe(prompt, dest):
    """Higher-quality key frame on fal (paid, ~$0.06). Returns (local_path, hosted_url) or None."""
    if not FAL_KEY or _spent[0] + FAL_IMAGE_USD + FAL_CLIP_USD > AI_BUDGET_USD:
        return None
    full = (prompt + ". Photorealistic cinematic documentary still, dramatic natural lighting, rich detail, "
            "vertical composition. No text, no letters, no labels, no logos, no watermark.")
    try:
        r = _post_json(f"https://fal.run/{FAL_IMAGE_MODEL}",
                       {"prompt": full, "aspect_ratio": "9:16", "num_images": 1, "output_format": "jpeg",
                        "safety_tolerance": "2"},
                       {"Authorization": f"Key {FAL_KEY}"}, timeout=180)
    except urllib.error.HTTPError as e:
        print(f"!! fal keyframe failed: {e.code} {e.read()[:300]!r}")
        return None
    _spent[0] += FAL_IMAGE_USD
    url = r["images"][0]["url"]
    raw = dest + ".raw.jpg"
    open(raw, "wb").write(_get(url, 120))
    _ff("-i", raw, "-vf", "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920", dest)
    return dest, url


def _public_url_for(path):
    """fal needs a URL it can fetch. Upload the key frame as an asset of a scratch release in this
    (public) repo using the workflow token."""
    repo, tok = os.environ.get("GITHUB_REPOSITORY"), os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    tag = "keyframes-" + os.environ.get("JOB_ID", "local")
    if not (repo and tok):
        return None
    subprocess.run(["gh", "release", "create", tag, "--title", tag, "--notes", "key frames", "--repo", repo],
                   capture_output=True)
    subprocess.run(["gh", "release", "upload", tag, path, "--clobber", "--repo", repo], check=True,
                   capture_output=True)
    return f"https://github.com/{repo}/releases/download/{tag}/{os.path.basename(path)}"


def _fal_video(image_path, motion_prompt, dest, img_url=None):
    if not FAL_KEY or _spent[0] + FAL_CLIP_USD > AI_BUDGET_USD:
        return None
    img_url = img_url or _public_url_for(image_path)
    if not img_url:
        return None
    hdr = {"Authorization": f"Key {FAL_KEY}"}
    body = {"prompt": motion_prompt + ". Smooth cinematic camera movement, realistic physics, documentary footage.",
            "image_url": img_url, "duration": "5",
            "negative_prompt": "text, watermark, distortion, morphing, blur, low quality, cartoon"}
    sub = _post_json(f"https://queue.fal.run/{FAL_MODEL}", body, hdr)
    _spent[0] += FAL_CLIP_USD
    status_url, resp_url = sub["status_url"], sub["response_url"]
    for _ in range(120):  # up to ~10 min
        st = json.loads(_get(status_url, 30, hdr))
        if st.get("status") == "COMPLETED":
            break
        time.sleep(5)
    if st.get("status") != "COMPLETED":
        raise RuntimeError(f"fal video not completed: {st}")
    out = json.loads(_get(resp_url, 60, hdr))
    open(dest, "wb").write(_get(out["video"]["url"], 240))
    return dest


# ---------------------------------------------------------------- scene assembly
def _render_part(src, start, length, still, dest):
    vf_cover = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920"
    if still:
        frames = max(1, round(length * 30))
        _ff("-loop", "1", "-i", src, "-t", f"{length:.3f}", "-vf",
            f"scale=2160:3840,zoompan=z='min(1+0.0007*on,1.15)':d={frames}:s=1080x1920:fps=30,"
            + GRADE + ",format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", dest)
    else:
        _ff("-ss", f"{start:.2f}", "-i", src, "-t", f"{length:.3f}", "-an", "-vf",
            vf_cover + ",fps=30," + GRADE + ",format=yuv420p", "-c:v", "libx264", "-preset", "veryfast",
            "-crf", "18", dest)


def scene_visuals(scene_id, shots, seconds, out_dir, work):
    os.makedirs(work, exist_ok=True)
    os.makedirs(out_dir, exist_ok=True)
    shots = [s for s in shots if s.get("show_en")]
    if not shots:
        return None
    length = seconds / len(shots)
    parts = []
    for i, shot in enumerate(shots):
        tag = f"{scene_id}.{i}"
        part = os.path.join(work, f"{scene_id}_{i}.mp4")
        rec = {"shot": tag, "show": shot["show_en"]}
        ai_first = os.environ.get("VISUAL_MODE") == "ai_video" or shot.get("ai")
        best = _best_stock(shot, length) if PIXABAY_KEY and not ai_first else None
        use_stock = bool(best and best[0] >= STOCK_MIN)
        if not use_stock:
            if best:
                rec["stock_best"] = {"score": best[0], "sees": best[1]}
            kf_path = os.path.join(work, f"kf_{scene_id}_{i}.jpg")
            # "still" shots use the free image model only (cheap filler); others may use paid fal
            fk = None if shot.get("still") else _fal_keyframe(shot.get("image_en") or shot["show_en"], kf_path)
            key, key_url = fk if fk else (_flux(shot.get("image_en") or shot["show_en"], kf_path), None)
            if fk:
                print(f"      keyframe {tag}: fal {FAL_IMAGE_MODEL}")
            clip = None
            if shot.get("clip_url"):
                clip = os.path.join(work, f"reuse_{scene_id}_{i}.mp4")
                open(clip, "wb").write(_get(shot["clip_url"], 240))
                rec.update(source="ai video (reused)", score=None, sees="")
                key = None
            if key and not shot.get("still"):
                for attempt in range(2):
                    try:
                        clip = _fal_video(key, shot.get("motion_en") or shot["show_en"],
                                          os.path.join(work, f"ai_{scene_id}_{i}_{attempt}.mp4"), key_url)
                    except Exception as e:
                        print(f"!! AI video failed for {tag}: {e}")
                        clip = None
                    if not clip:
                        break
                    score, sees = rate(_frame_jpeg(clip, 2.5), shot["show_en"])
                    rec.update(source="ai video", score=score, sees=sees)
                    if score is None or score >= AI_MIN:
                        break
            if clip and not shot.get("clip_url"):
                keep = os.environ.get("AI_CLIPS_DIR", "out/ai_clips")
                os.makedirs(keep, exist_ok=True)
                kept = os.path.join(keep, f"ai_{os.environ.get('JOB_ID','job')}_{scene_id}_{i}.mp4")
                subprocess.run(["cp", clip, kept])
                rec["kept_clip"] = os.path.basename(kept)
            if clip:
                if length > 4.7:
                    slow = os.path.join(work, f"slow_{scene_id}_{i}.mp4")
                    f = min(1.6, length / 4.7)
                    _ff("-i", clip, "-an", "-vf", f"setpts={f:.3f}*PTS,minterpolate=fps=30:mi_mode=blend", slow)
                    clip = slow
                _render_part(clip, 0.15, length, False, part)
            elif key:
                score, sees = rate(open(key, "rb").read(), shot["show_en"])
                ai_score = 4 if score is None else score
                # a stock clip that scores at least as well as the still is better (it moves)
                if best and best[0] >= ai_score:
                    use_stock = True
                else:
                    _render_part(key, 0, length, True, part)
                    rec.update(source="ai still", score=score, sees=sees)
            elif best:
                use_stock = True
            elif parts:
                part = parts[-1]  # nothing at all: hold the previous shot
                rec.update(source="repeat previous", score=None, sees="")
            else:
                print(f"!! no visual for {tag}")
                continue
        if use_stock:
            score, sees, h = best
            _used.add(h["id"])
            src, start = _stock_clip(h, length, work)
            _render_part(src, start, length, False, part)
            rec.update(source=f"stock pixabay {h['id']}", score=score, sees=sees)
        print(f"   shot {tag}: {rec['source']} score={rec.get('score')} sees={rec.get('sees')!r}")
        REPORT.append(rec)
        parts.append(part)
    lst = os.path.join(work, f"{scene_id}_list.txt")
    open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    dest = os.path.join(out_dir, f"{scene_id}.mp4")
    _ff("-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", dest)
    return os.path.basename(dest)


def spent_usd():
    return round(_spent[0], 2)
