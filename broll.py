"""
Real stock footage for every scene (Pixabay video API, free).
For each scene: split its duration into shots of ~2.6 s, search Pixabay for each shot with the
scene's English b-roll queries, download the best clip, crop to 1080x1920 and apply one shared
"documentary" grade (teal/orange, contrast, vignette, fine grain) so clips from different
cameras look like one film. Result: public/bg/<scene>.mp4 (no audio).
"""
import json, math, os, subprocess, urllib.error, urllib.parse, urllib.request

KEY = os.environ.get("PIXABAY_API_KEY", "").strip()
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
SHOT = 2.6
GRADE = ("eq=contrast=1.10:saturation=0.92:gamma=0.97,"
         "colorbalance=rs=-0.04:bs=0.06:rh=0.06:bh=-0.05,"
         "vignette=PI/5,noise=alls=6:allf=t")
_cache, _used = {}, set()


def _search(q):
    if q in _cache:
        return _cache[q]
    url = "https://pixabay.com/api/videos/?" + urllib.parse.urlencode(
        {"key": KEY, "q": q, "per_page": 30, "safesearch": "true", "order": "popular"})
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            hits = json.load(r).get("hits", [])
    except urllib.error.HTTPError as e:
        print(f"!! pixabay search failed for {q!r}: {e.code} {e.read()[:200]!r} (key length {len(KEY)})")
        hits = []
    except Exception as e:
        print(f"!! pixabay search failed for {q!r}: {e}")
        hits = []
    _cache[q] = hits
    return hits


BAD_TAGS = ("green screen", "greenscreen", "chroma", "blue screen", "animation", "cartoon",
            "3d", "render", "background", "loop", "abstract", "toy", "drone")


def _relevant(h, q):
    tags = h.get("tags", "").lower()
    if any(b in tags for b in BAD_TAGS):
        return False
    # the clip's tags must mention the main subject of the query (its first word)
    return q.split()[0].lower() in tags


def _is_keyed(path, start):
    """Reject green/blue-screen clips that slipped through the tags: sample one frame and
    count pixels that are pure key colour."""
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", f"{start + 0.5:.2f}", "-i", path,
                          "-frames:v", "1", "-vf", "scale=64:36", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True).stdout
    px = [raw[i:i + 3] for i in range(0, len(raw) - 2, 3)]
    keyed = sum(1 for r, g, b in px if (g > 150 and g > r * 1.6 and g > b * 1.6) or (b > 150 and b > r * 2 and b > g * 1.4 and g < 120))
    return bool(px) and keyed / len(px) > 0.2


def _pick(queries, need_sec):
    for q in queries:
        for h in _search(q):
            if h["id"] in _used or h.get("duration", 0) < need_sec + 0.6 or not _relevant(h, q):
                continue
            v = h["videos"]
            # prefer 4K (sharp after vertical crop), then 1080p
            for k in ("large", "medium"):
                f = v.get(k) or {}
                if f.get("url") and f.get("size", 0) < 120_000_000:
                    _used.add(h["id"])
                    return h["id"], f["url"], h.get("duration", 0), q
    return None


def _download(vid, url, cache_dir):
    dest = os.path.join(cache_dir, f"{vid}.mp4")
    if not os.path.exists(dest):
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=180) as r, open(dest, "wb") as f:
            while chunk := r.read(1 << 20):
                f.write(chunk)
    return dest


def scene_broll(scene_id, queries, seconds, out_dir, cache_dir):
    if not (KEY and queries):
        return None
    os.makedirs(cache_dir, exist_ok=True)
    n = max(1, math.ceil(seconds / SHOT))
    lens = [seconds / n] * n
    parts = []
    for i, ln in enumerate(lens):
        rot = queries[i % len(queries):] + queries[:i % len(queries)]  # vary query per shot
        src = None
        for _ in range(4):  # retry when a clip turns out to be a green-screen
            hit = _pick(rot, ln)
            if not hit:
                break
            vid, url, dur, q = hit
            cand = _download(vid, url, cache_dir)
            start = max(0.0, min(1.0, dur - ln - 0.3))  # skip shaky first frames when possible
            if _is_keyed(cand, start):
                print(f"   skip pixabay {vid}: green/blue screen")
                continue
            src = cand
            break
        if not src:
            continue
        part = os.path.join(cache_dir, f"{scene_id}_{i}.mp4")
        vf = ("scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,"
              + GRADE + ",format=yuv420p")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{start:.2f}", "-i", src,
                        "-t", f"{ln:.3f}", "-an", "-vf", vf, "-c:v", "libx264", "-preset", "veryfast",
                        "-crf", "18", part], check=True)
        print(f"   shot {scene_id}.{i}: pixabay {vid} ({q})")
        parts.append(part)
    if not parts:
        return None
    # if some shots failed, stretch the list by repeating clips so the scene is still covered
    while len(parts) < n:
        parts.append(parts[len(parts) % max(1, len(parts))])
    lst = os.path.join(cache_dir, f"{scene_id}_list.txt")
    open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    os.makedirs(out_dir, exist_ok=True)
    dest = os.path.join(out_dir, f"{scene_id}.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
                    "-c", "copy", dest], check=True)
    return os.path.basename(dest)


def whoosh(dest):
    """Short synthetic whoosh used on every scene change."""
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                    "anoisesrc=d=0.7:c=pink:a=0.6", "-af",
                    "highpass=f=250,lowpass=f=4000,afade=t=in:d=0.3,afade=t=out:st=0.3:d=0.4,volume=0.5",
                    dest], check=True)
