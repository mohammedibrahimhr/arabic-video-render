"""The Hidden Dot cloud engine (contract dot-engine/1).
Stages: voice -> clips (repeatable once per scene) -> render. State lives in one release per job, so any stage can resume.
Modes: dry_run (synthetic, free) | replay (already-paid media, free) | live (paid; needs the repo switch, an approval and a cap)."""
import base64, hashlib, json, math, os, re, subprocess, sys, time, traceback, urllib.error, urllib.request
import cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import identity, look, sound
CONTRACT = "dot-engine/1"; HERE = os.path.dirname(os.path.abspath(__file__)); V0 = .12; SPEED = 1.07; STRETCH = 1.08; MAX_ATTEMPTS = 2; HARD_CAP = 5.0
MUSE = "meta/muse-video-2/text-to-video"; TTS = "google/gemini-3.8-flash-tts"; ROUTE = "dot_cinematic_motion"
STYLE = ("Photorealistic cinematic documentary footage, vertical framing, one single unbroken continuous shot with no cuts and no dissolves. The guide of the film is one small, perfectly round, glowing orange ball of light, "
         "about the size of an orange, smooth and featureless, clearly visible from the very first frame to the last frame, never hidden, never leaving the picture, moving slowly without a long light trail. It is the only orange object and the only orange light. Everything else keeps natural muted colours.")
LEAD = "The glowing orange ball leads this shot and everything follows it: {does}. Because of the ball, this happens: {causes}. The ball is in plain view in the last moment of the shot."
SEEN = "clearly visible from the very first frame to the last frame, never hidden, never leaving the picture, moving slowly without a long light trail"
WAITS = "clean and round whenever it is in the picture, without a long light trail"
ASIDE = "The main action fills the middle of the frame and is seen clearly, with nothing in front of it. Until its moment the glowing orange ball waits small at the edge of the picture or just outside it, never in the middle and never crossing the action. Then comes its moment: {does}. Because of the ball, this happens: {causes}. The ball is in plain view in the last moment of the shot."
SPLITS = "it is one ball at the start and one ball at the end, and in between it is many small round dots of the same orange"
MANY = "The shot begins with the one glowing orange ball. It splits into thousands of tiny, crisp, evenly spaced glowing dots of the same orange, which settle exactly on the surface or path they explain and make its hidden shape visible: {does}. Because of the dots, this becomes clear: {causes}. Then all the dots fly back together into the same single glowing orange ball, which floats in plain view in the last moment of the shot."
def shot(s, q):
    """The full request for one clip. lead: the dot guides the action. aside: it gives the action the frame, then enters. many: it splits into thousands of dots that show something hidden, then becomes one again."""
    d = s["dot"]; r = d.get("presence", "lead"); t = {"lead": LEAD, "aside": ASIDE, "many": MANY}[r].format(does=d["does_en"].strip(" ."), causes=d["causes_en"].strip(" ."))
    seen = {"lead": SEEN, "aside": WAITS, "many": SPLITS}[r]
    return f"{STYLE.replace(SEEN, seen)} {q} {t} {END}"
END = "Realistic scale, realistic materials, natural physics. No text, no letters, no labels, no logos, no speech, no music, only natural ambient sound."
VOICE_STYLE = ("Native Cairene Egyptian Arabic, natural colloquial pronunciation, warm confident male documentary narrator telling a gripping secret. Energetic pace, strong punchy opening line, "
               "short suspense pause before the surprise, calm satisfying last line. Read the exact script with no added words.")
class Stop(Exception):
    def __init__(s, code, msg): super().__init__(msg); s.code = code
def need(ok, code, msg):
    if not ok: raise Stop(code, msg)
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)

# ---------- state: one GitHub release per job (or a folder in tests)
class Store:
    def __init__(s, job, work, repo=None): s.tag = "dot-" + job; s.dir = work; s.repo = repo; os.makedirs(work, exist_ok=True); s._names = None
    def _gh(s, *a, check=True): return subprocess.run(["gh", *a, "--repo", s.repo], capture_output=True, text=True, check=check)
    def names(s):
        if not s.repo: return set(os.listdir(s.dir))
        if s._names is None:
            r = s._gh("release", "view", s.tag, "--json", "assets", check=False)
            if r.returncode:
                need("not found" in (r.stderr or "").lower(), "STATE", "could not read job state; stopping rather than risking a second charge")
                s._gh("release", "create", s.tag, "--title", s.tag, "--notes", "Automated draft. Not reviewed, not published.", "--prerelease", "--target", os.environ.get("GITHUB_SHA", "main")); s._names = set()
            else: s._names = {x["name"] for x in json.loads(r.stdout)["assets"]}
        return s._names
    def path(s, n): return os.path.join(s.dir, n)
    def put(s, *names):
        if s.repo: s.names(); s._gh("release", "upload", s.tag, *[s.path(n) for n in names], "--clobber"); s._names |= set(names)
    def get(s, n):
        if s.repo and not os.path.exists(s.path(n)): s._gh("release", "download", s.tag, "-p", n, "-D", s.dir, "--clobber")
        return s.path(n)
    def save(s, n, o): json.dump(o, open(s.path(n), "w"), ensure_ascii=False, indent=1); s.put(n)
    def load(s, n): return json.load(open(s.get(n)))
    def url(s, n): return f"https://github.com/{s.repo}/releases/download/{s.tag}/{n}" if s.repo else "file://" + s.path(n)

# ---------- paid calls: every submission is recorded before it happens and never repeated
class Fal:
    def __init__(s, key): s.h = {"Authorization": "Key " + key, "Content-Type": "application/json"}
    def http(s, u, b=None, h=None, t=180):
        with urllib.request.urlopen(urllib.request.Request(u, data=json.dumps(b).encode() if b is not None else None, headers=h or s.h), timeout=t) as f: return f.read()
    def poll(s, u, b=None, tries=4):                                   # reads only; retrying these never costs money
        for i in range(tries):
            try: return s.http(u, b)
            except (urllib.error.URLError, TimeoutError) as e:
                if isinstance(e, urllib.error.HTTPError) and e.code < 500 and e.code != 429: raise
                if i == tries - 1: raise
                time.sleep(3 * (i + 1))
    def price(s, ep):
        for p in json.loads(s.poll("https://api.fal.ai/v1/models/pricing?endpoint_id=" + ep))["prices"]:
            if p["endpoint_id"] == ep: need(p["currency"] == "USD" and num(p["unit_price"]) and p["unit_price"] > 0, "PRICE", "unreadable price"); return p["unit_price"], p["unit"]
        raise Stop("PRICE", "no live price for " + ep)
    def submit(s, ep, body): return json.loads(s.http("https://queue.fal.run/" + ep, body))
    def status(s, r): return json.loads(s.poll(r["status_url"])).get("status")
    def result(s, r): return json.loads(s.poll(r["response_url"]))
    def download(s, u, p): open(p, "wb").write(s.http(u, h={"User-Agent": "Mozilla/5.0"}, t=300))
def bought(store, name): f = f"ledger-{name}.json"; return f in store.names() and store.load(f)["state"] != "REJECTED"   # a refused request cost nothing and may be sent again
def buy(store, fal, name, ep, body, cost, wait):
    """Submit once. A crash between 'about to submit' and 'submitted' needs a human, never an automatic second charge."""
    f = f"ledger-{name}.json"
    if bought(store, name):
        L = store.load(f); need(L["state"] != "INTENT", "LEDGER", f"{name}: an earlier run stopped during submission; check the fal dashboard before continuing")
    else:
        L = {"name": name, "endpoint": ep, "cost_usd": round(cost, 4), "state": "INTENT", "at": int(time.time())}; store.save(f, L)
        try: r = fal.submit(ep, body)
        except urllib.error.HTTPError as e:
            if 400 <= e.code < 500: L.update(state="REJECTED", cost_usd=0, error=e.code); store.save(f, L); raise Stop("PROVIDER", f"{name}: provider refused the request ({e.code}); nothing charged")
            raise Stop("LEDGER", f"{name}: provider error {e.code} during submission; check the fal dashboard")
        except Exception: raise Stop("LEDGER", f"{name}: connection lost during submission; check the fal dashboard")
        L.update(state="SUBMITTED", request={k: r[k] for k in ("request_id", "status_url", "response_url")}); store.save(f, L)
    need(L["state"] in ("SUBMITTED", "DONE"), "PROVIDER", f"{name}: earlier request was {L['state']}")
    end = time.time() + wait
    while L["state"] == "SUBMITTED":
        st = fal.status(L["request"])
        if st == "COMPLETED": break
        need(st in ("IN_QUEUE", "IN_PROGRESS"), "PROVIDER", f"{name}: provider status {st}"); need(time.time() < end, "TIMEOUT", f"{name}: still generating; run the same job again to pick it up without paying twice"); time.sleep(5)
    return L
def spent(store): return round(sum(store.load(n)["cost_usd"] for n in store.names() if n.startswith("ledger-")), 4)

# ---------- contract
def check_job(j):
    need(isinstance(j, dict) and j.get("contract") == CONTRACT, "CONTRACT", "unknown contract"); need(re.fullmatch(r"[a-z0-9][a-z0-9-]{5,60}", str(j.get("job_id"))), "CONTRACT", "bad job_id")
    need(j.get("stage") in ("voice", "clips", "render") and j.get("mode") in ("dry_run", "replay", "live"), "CONTRACT", "bad stage or mode"); p = j.get("package"); need(isinstance(p, dict), "CONTRACT", "package missing")
    C, S = p.get("cues"), p.get("scenes"); need(isinstance(C, list) and 6 <= len(C) <= 40 and all(c.get("id") == i + 1 and isinstance(c.get("text_ar"), str) and c["text_ar"].strip() == c["text_ar"] and c["text_ar"] for i, c in enumerate(C)), "CONTRACT", "invalid cues")
    need(" ".join(c["text_ar"] for c in C) == p.get("voiceover_ar"), "CONTRACT", "cues differ from the locked script")
    for c in C: need(not c.get("spoken_ar") or sound.bare(c["spoken_ar"]) == sound.bare(c["text_ar"]), "CONTRACT", f"spoken copy changes words in cue {c['id']}")
    need(isinstance(S, list) and 5 <= len(S) <= 9, "CONTRACT", "5-9 scenes required"); n = 1; seen = set()
    for i, s in enumerate(S):
        need(s.get("scene_id") == i + 1 and s.get("first_cue") == n and isinstance(s.get("last_cue"), int) and s["last_cue"] >= n and s["last_cue"] <= len(C), "CONTRACT", "scene cue gap or overlap"); n = s["last_cue"] + 1
        need(s.get("render_method") == ROUTE, "ROUTE", f"scene {i + 1} uses {s.get('render_method')}, which this engine does not produce"); q = s.get("prompt_en"); need(isinstance(q, str) and 60 <= len(q) <= 2500 and "orange ball" in q.lower() and q not in seen, "CONTRACT", f"scene {i + 1} prompt invalid, repeated or without the orange ball"); seen.add(q)
        g = s.get("dot"); need(isinstance(g, dict) and all(isinstance(g.get(k), str) and 8 <= len(g[k].strip()) <= 260 for k in ("does_en", "causes_en")), "IDENTITY", f"scene {i + 1} does not say what the orange dot does and what it causes; the dot must drive every scene")
        need(g.get("presence", "lead") in ("lead", "aside", "many"), "IDENTITY", f"scene {i + 1}: the dot leads, waits aside or becomes many"); need(g.get("presence", "lead") == "lead" or 0 < i < len(S) - 1, "IDENTITY", "the dot leads the first and the last scene")
        o = s.get("overlay"); need(o is None or (o.get("type") == "opposing_forces" and all(isinstance(o.get(k), str) and 1 <= len(o[k]) <= 14 for k in ("left_label_ar", "right_label_ar")) and s["first_cue"] <= o.get("cue", 0) <= s["last_cue"]), "CONTRACT", f"scene {i + 1} overlay invalid")
    need(sum(s["dot"].get("presence") == "many" for s in S) <= 2, "IDENTITY", "the dot may become many in two scenes at most")
    need(n == len(C) + 1, "CONTRACT", "scenes do not cover the script")
    r = p.get("reveal_phrase_ar"); hit = [c["id"] for c in C if isinstance(r, str) and sound.find_phrase(c["text_ar"].split(), r)]; need(len(hit) == 1, "CONTRACT", "reveal phrase must appear in exactly one cue")
    need(.2 <= hit[0] / len(C) <= .85, "CONTRACT", "reveal is too early or too late"); need(all(s["dot"].get("presence") != "aside" for s in S if s["first_cue"] <= hit[0] <= s["last_cue"]), "IDENTITY", "the dot leads the reveal scene"); return hit[0]
def fingerprint(p): return hashlib.sha256(json.dumps([p["voiceover_ar"], [(s["first_cue"], s["last_cue"]) for s in p["scenes"]]], ensure_ascii=False).encode()).hexdigest()
def paid_ok(j, scope):
    need(os.environ.get("DOT_ENGINE_LIVE") == "true", "LOCKED", "paid generation is switched off in the repository (variable DOT_ENGINE_LIVE)")
    a = j.get("authorization") or {}; need(a.get("approved") is True and a.get("scope") == scope and num(a.get("max_usd")) and 0 < a["max_usd"] <= HARD_CAP, "UNAUTHORIZED", f"no valid approval for {scope}")
    need(os.environ.get("FAL_API_KEY", "").strip() or scope == "voice", "CONFIG", "FAL_API_KEY secret missing"); return a["max_usd"]

# ---------- stage 1: voice
def fake_voice(cues, path):
    """A hum per word at a natural pace, so the whole pipeline can run for free."""
    t, H, parts = .1, [], [np.zeros(2400)]
    for c in cues:
        for w in c["text_ar"].split():
            d = .16 + .055 * len(sound.letters(w)); x = np.arange(int(d * 24000)) / 24000; parts += [np.sin(2 * np.pi * 150 * x) * np.hanning(len(x)) * .4, np.zeros(1200)]; H.append([t, t + d, w]); t += d + .05
        parts.append(np.zeros(4800)); t += .2
    import wave; w = wave.open(path, "wb"); w.setparams((1, 2, 24000, 0, "NONE", "")); w.writeframes((np.concatenate(parts) * 32767).astype("<i2").tobytes()); w.close(); return H
def stage_voice(j, store):
    p = j["package"]; mode = j["mode"]; need(not identity.changed(), "IDENTITY", "the channel identity was changed without approval: " + ", ".join(identity.changed()))
    if "voice.json" in store.names():
        V = store.load("voice.json"); need(V["fingerprint"] == fingerprint(p), "IDENTITY", "this job already has a voice for a different script"); return V
    v = j.get("voice") or {}; raw = store.path("raw.wav"); cost = 0.0; heard = None; prov = v.get("provider", "fal_gemini"); name = v.get("name", "Iapetus")
    if mode == "dry_run": heard = fake_voice(p["cues"], raw); prov = "synthetic"
    elif mode == "replay": subprocess.run(["cp", os.path.join(os.environ["DOT_REPLAY"], v["replay_file"]), raw], check=True); prov = "replay"
    elif prov == "supplied":
        need(re.match(r"https://\S+$", str(v.get("audio_url"))) and re.fullmatch("[a-f0-9]{64}", str(v.get("audio_sha256"))), "CONTRACT", "supplied voice needs an https URL and its sha256"); Fal("").download(v["audio_url"], raw); need(sha(raw) == v["audio_sha256"], "IDENTITY", "supplied voice does not match its sha256")
    else:
        cap = paid_ok(j, "voice"); text = "\n".join(c.get("spoken_ar") or c["text_ar"] for c in p["cues"]); need(len(text) <= 2500, "CONTRACT", "script too long for one voice request"); cost = round(.05 * len(text) / 1000 + .01, 4); need(cost <= cap, "BUDGET", "voice costs more than approved")
        if prov == "fal_gemini":
            need(os.environ.get("FAL_API_KEY", "").strip(), "CONFIG", "FAL_API_KEY secret missing"); fal = Fal(os.environ["FAL_API_KEY"].strip()); L = buy(store, fal, "voice", TTS, {"prompt": text, "style_instructions": VOICE_STYLE, "voice": name}, cost, 600); fal.download(fal.result(L["request"])["audio"]["url"], raw)
        elif prov == "google_gemini":
            k = os.environ.get("GEMINI_API_KEY", "").strip(); need(k, "CONFIG", "GEMINI_API_KEY secret missing (needed for the Ludo voice)"); need("ledger-voice.json" not in store.names(), "LEDGER", "a voice request was already sent for this job; Google cannot return it again"); L = {"name": "voice", "endpoint": "google/" + name, "cost_usd": cost, "state": "INTENT", "at": int(time.time())}; store.save("ledger-voice.json", L)
            b = {"contents": [{"role": "user", "parts": [{"text": text, "speechMetadata": {"style": VOICE_STYLE}}]}], "generationConfig": {"responseModalities": ["AUDIO"], "temperature": 1, "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": name}}}}}
            r = json.loads(Fal("").http("https://generativelanguage.googleapis.com/v1beta/models/gemini-3.8-flash-tts:generateContent", b, {"x-goog-api-key": k, "Content-Type": "application/json"})); d = [q["inlineData"] for q in r["candidates"][0]["content"]["parts"] if q.get("inlineData")]; need(len(d) == 1, "PROVIDER", "expected one audio part")
            pcm = base64.b64decode(d[0]["data"]); f = [] if pcm[:4] == b"RIFF" else ["-f", "s16le", "-ar", "24000", "-ac", "1"]; open(raw + ".in", "wb").write(pcm); subprocess.run(["ffmpeg", "-v", "error", "-y", *f, "-i", raw + ".in", raw], check=True); L["state"] = "DONE"; store.save("ledger-voice.json", L)
        else: raise Stop("CONTRACT", "unknown voice provider")
    speed = 1.0 if mode == "dry_run" else float(v.get("speed", SPEED)); need(.9 <= speed <= 1.2, "CONTRACT", "voice speed out of range")
    sound.master(raw, store.path("voice.wav"), speed); dur = sound.seconds_of(store.path("voice.wav"))
    if heard is None: heard = sound.recognise(store.path("voice.wav"))
    T = sound.align(p["cues"], heard, round(dur, 3)); need(T["words"], "VOICE", "the recording does not match the script")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", store.path("voice.wav"), "-b:a", "96k", store.path("voice.mp3")], check=True)
    P = plan(p, T, dur); price = .04
    if mode == "live": price, unit = Fal(os.environ["FAL_API_KEY"].strip()).price(MUSE); need(unit == "seconds", "PRICE", "video price is no longer per second")
    sec = sum(s["generate_seconds"] for s in P)
    V = {"fingerprint": fingerprint(p), "provider": prov, "voice": name, "duration_seconds": round(dur, 3), "duration_pass": 40 <= dur <= 88, "script_match": T["match"], "script_match_pass": T["match"] >= .9, "unsure_words": T["unsure_words"], "audio_url": store.url("voice.wav"), "preview_url": store.url("voice.mp3"), "audio_sha256": sha(store.path("voice.wav")),
         "cost_usd": cost, "cues": T["cues"], "words": T["words"], "speech_end": T["end"], "scenes": P, "quote": {"model": MUSE, "usd_per_second": price, "seconds": sec, "first_pass_usd": round(sec * price, 2), "with_retakes_usd": round(min(HARD_CAP, sec * price * 1.35), 2)}}
    store.put("voice.wav", "voice.mp3"); store.save("package.json", p); store.save("voice.json", V); return V
def plan(p, T, dur):
    st = {c["id"]: c["start"] for c in T["cues"]}; b = [0.0] + [round(st[s["first_cue"]] + V0 - .1, 3) for s in p["scenes"][1:]] + [round(dur + V0 + .2, 3)]; out = []
    for i, s in enumerate(p["scenes"]):
        d = round(b[i + 1] - b[i], 3); need(d >= 2.0, "PLAN", f"scene {i + 1} would last only {d}s; merge it with a neighbour"); need(d <= 30, "PLAN", f"scene {i + 1} is too long")
        out.append({"scene_id": i + 1, "start": b[i], "dur": d, "generate_seconds": int(min(30, max(4, math.ceil(d / STRETCH - 1e-6))))})
    return out

# ---------- stage 2: clips
def _inspect(a): cv2.setNumThreads(1); return inspect(*a)
def fake_clip(path, sec, i, bad=False):
    q = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "720x1280", "-r", "24", "-i", "-", "-f", "lavfi", "-i", "anoisesrc=a=0.02", "-shortest", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", path], stdin=subprocess.PIPE)
    rng = np.random.default_rng(i); bg = cv2.GaussianBlur(cv2.resize(rng.integers(30, 150, (40, 24, 3), np.uint8), (900, 1460), interpolation=cv2.INTER_CUBIC), (0, 0), 3); n = int(sec * 24)
    for k in range(n):
        t = k / n; f = bg[int(90 + 80 * math.sin(6 * t)):][:1280, int(90 * t) + 20:][:, :720].copy(); x, y = int(360 + 190 * math.sin(3 * t + i)), int(600 + 210 * math.cos(2.3 * t + i))
        if not bad: g = np.zeros((320, 180, 3), np.uint8); cv2.circle(g, (x // 4, y // 4), 16, (150, 70, 10), -1); f = cv2.add(f, cv2.resize(cv2.GaussianBlur(g, (0, 0), 7), (720, 1280))); cv2.circle(f, (x, y), 38, (255, 140, 25), -1, cv2.LINE_AA)
        q.stdin.write(f.tobytes())
    q.stdin.close(); need(q.wait() == 0, "ENCODE", "synthetic clip failed")
def inspect(path, d):
    """Machine facts about the clip that was actually produced."""
    v = cv2.VideoCapture(path); w, h, fps, n = v.get(3), v.get(4), v.get(5), v.get(7); v.release(); need(n > 24 and fps > 0, "CLIP", "clip did not decode"); F, used = look.load(path, d); P, cover = look.track(F); g = [cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (90, 160)) for f in F[::6]]
    move = float(np.mean([cv2.absdiff(a, b).mean() for a, b in zip(g, g[1:])])) if len(g) > 1 else 0; ix = np.linspace(0, len(F) - 1, 8).astype(int); tiles = [cv2.resize(F[i], (252, 448), interpolation=cv2.INTER_AREA) for i in ix]; sheet = np.vstack([np.hstack(tiles[:4]), np.hstack(tiles[4:])])
    head = float((P[:max(6, len(P) // 5), 3] > .5).mean()); tail = float((P[-12:, 3] > .5).mean()); r = {"actual_duration_seconds": round(n / fps, 3), "aspect_ratio": "9:16" if abs(w / h - 9 / 16) < .01 else f"{w:.0f}:{h:.0f}", "dot_coverage": round(cover, 3), "dot_at_start": round(head, 3), "dot_at_end": round(tail, 3), "motion_score": round(move, 2), "black_share": round(float(np.mean([f.mean() < 6 for f in F])), 3)}
    r["issues"] = [m for bad, m in ((r["aspect_ratio"] != "9:16", "wrong shape"), (r["actual_duration_seconds"] * STRETCH + .06 < d, "too short for its narration"), (cover < .6, LOST), (tail < .5, "orange dot not in view at the end, where it makes the cut"), (move < .6, "almost no movement"), (r["black_share"] > .05, "black frames")) if bad]; return r, sheet
LOST = "orange dot missing for much of the shot"
INSPECT = inspect
def stage_clips(j, store):
    p = j["package"]; V = store.load("voice.json"); need(V["fingerprint"] == fingerprint(p), "IDENTITY", "package differs from the approved voice"); need(V["duration_pass"] and V["script_match_pass"], "VOICE", "voice did not pass its checks"); mode = j["mode"]
    R = store.load("clips.json") if "clips.json" in store.names() else {"scenes": {}}; retake = {r["scene_id"]: r for r in j.get("retakes") or []}; todo = []
    for s, pl in zip(p["scenes"], V["scenes"]):
        k = str(s["scene_id"]); have = R["scenes"].get(k); att = 1
        if have and s["scene_id"] not in retake: continue
        if s["scene_id"] in retake:
            need(have, "RETAKE", f"scene {k} has nothing to retake"); att = retake[s["scene_id"]].get("attempt"); need(isinstance(att, int) and 2 <= att <= MAX_ATTEMPTS, "RETAKE", "retake limit reached")
            if have["attempt"] == att: continue
        q = retake.get(s["scene_id"], {}).get("prompt_en") or s["prompt_en"]; need(60 <= len(q) <= 2500 and "orange ball" in q.lower(), "CONTRACT", f"scene {k} prompt lost the orange ball"); todo.append((s, pl, att, q))
    price = 0.0
    if todo and mode == "live":
        cap = paid_ok(j, "clips"); fal = Fal(os.environ["FAL_API_KEY"].strip()); price, unit = fal.price(MUSE); need(unit == "seconds", "PRICE", "video price is no longer per second"); need(price <= V["quote"]["usd_per_second"] * 1.001, "PRICE", f"live price rose to ${price}/s since approval; ask again")
        new = sum(pl["generate_seconds"] * price for s, pl, a, q in todo if not bought(store, f"s{s['scene_id']:02d}-{a}")); vis = round(spent(store) - (store.load("ledger-voice.json")["cost_usd"] if "ledger-voice.json" in store.names() else 0), 4)
        need(vis + new <= cap + 1e-6, "BUDGET", f"would reach ${vis + new:.2f}, above the approved ${cap:.2f}"); need(spent(store) + new <= HARD_CAP + 1e-6, "BUDGET", "would pass the $5 ceiling")
    def one(x):
        s, pl, a, q = x; n = f"s{s['scene_id']:02d}-{a}"; f = n + ".mp4"
        if mode == "live":
            if f not in store.names(): L = buy(store, fal, n, MUSE, {"prompt": shot(s, q), "duration": pl["generate_seconds"], "resolution": "720p", "aspect_ratio": "9:16"}, pl["generate_seconds"] * price, 1500); fal.download(fal.result(L["request"])["video"]["url"], store.path(f)); store.put(f)
            else: store.get(f); L = store.load(f"ledger-{n}.json")
            cost, ref = L["cost_usd"], "fal:" + L["request"]["request_id"]
        elif mode == "replay":
            c = s["replay"]; subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(c.get("from", 0)), "-i", os.path.join(os.environ["DOT_REPLAY"], c["file"]), *(["-t", str(c["take"])] if c.get("take") else []), "-c:v", "libx264", "-crf", "12", "-preset", "veryfast", "-c:a", "aac", store.path(f)], check=True); store.put(f); cost, ref = 0.0, "replay:" + c["file"]
        else: fake_clip(store.path(f), pl["generate_seconds"], s["scene_id"] * 10 + a, bad=(s["scene_id"] in (j.get("test_bad_scenes") or []) and a == 1)); store.put(f); cost, ref = 0.0, "synthetic"
        return s, pl, a, q, f, cost, ref
    from concurrent.futures import ThreadPoolExecutor
    errs, res = [], []
    if todo: store.names()
    with ThreadPoolExecutor(12 if mode == "live" else 2) as ex:                 # generation runs in parallel; one failure does not lose the others
        for f in [ex.submit(one, x) for x in todo]:
            try: res.append(f.result())
            except Exception as e: errs.append(e)
    work = [(store.get(x[4]), x[1]["dur"]) for x in res]
    seen = look.parallel(_inspect, work, 600) if inspect is INSPECT and len(work) > 1 else [_inspect(x) for x in work]
    for (s, pl, a, q, f, cost, ref), (facts, sheet) in zip(res, seen):
        if s["dot"].get("presence", "lead") != "lead" and facts.get("dot_coverage", 0) >= .12: facts["issues"] = [m for m in facts["issues"] if m != LOST]      # waiting aside or splitting is direction, not a fault
        sn = f"sheet-s{s['scene_id']:02d}-{a}.jpg"; cv2.imwrite(store.path(sn), sheet, [cv2.IMWRITE_JPEG_QUALITY, 82]); store.put(sn); old = R["scenes"].get(str(s["scene_id"]), {})
        R["scenes"][str(s["scene_id"])] = {"scene_id": s["scene_id"], "attempt": a, "render_method": ROUTE, "asset_type": "video", "asset_url": store.url(f), "sha256": sha(store.path(f)), "file": f, "cost_usd": round(old.get("cost_usd", 0) + cost, 4), "source_or_generation_ref": ref, "prompt_en": q, "required_seconds": pl["dur"], "sheet_url": store.url(sn), "sheet_file": sn, **facts}
    R["visual_cost_usd"] = round(sum(x["cost_usd"] for x in R["scenes"].values()), 4); store.save("clips.json", R)
    if errs: raise errs[0] if isinstance(errs[0], Stop) else Stop("CLIP", f"{len(errs)} clip(s) failed: {type(errs[0]).__name__}")
    out = {"visual_cost_usd": R["visual_cost_usd"], "scenes": []}
    for k in sorted(R["scenes"], key=int): x = dict(R["scenes"][k]); x["sheet_b64"] = base64.b64encode(open(store.get(x["sheet_file"]), "rb").read()).decode(); out["scenes"].append(x)
    return out

# ---------- stage 3: render
def stage_render(j, store):
    p = j["package"]; V = store.load("voice.json"); R = store.load("clips.json"); need(V["fingerprint"] == fingerprint(p), "IDENTITY", "package differs from the approved voice"); a = j.get("release") or {}; need(a.get("status") == "RENDER_HANDOFF_APPROVED", "UNAUTHORIZED", "assets were not released for render")
    need(sha(store.get("voice.wav")) == V["audio_sha256"] == a.get("audio_sha256"), "IDENTITY", "voice file is not the approved one"); S = []; W = V["words"]; first = {c["id"]: c["start"] for c in V["cues"]}
    need(len(R["scenes"]) == len(p["scenes"]) and [R["scenes"][str(i + 1)]["sha256"] for i in range(len(p["scenes"]))] == a.get("asset_sha256"), "IDENTITY", "clips are not the approved ones")
    cw = {}
    for w in W: cw.setdefault(w["cue"], []).append(w)
    rc = next(c for c in p["cues"] if sound.find_phrase(c["text_ar"].split(), p["reveal_phrase_ar"])); k = sound.find_phrase(rc["text_ar"].split(), p["reveal_phrase_ar"])[0]; burst = cw[rc["id"]][k]["at"] + V0 + .2
    for s, pl in zip(p["scenes"], V["scenes"]):
        f = R["scenes"][str(s["scene_id"])]["file"]; need(sha(store.get(f)) == R["scenes"][str(s["scene_id"])]["sha256"], "IDENTITY", f"clip {f} changed"); o = s.get("overlay"); end = pl["start"] + pl["dur"]
        S.append({"many": s["dot"].get("presence") == "many", "path": store.path(f), "start": pl["start"], "dur": pl["dur"], "overlays": [{"type": "opposing_forces", "at": min(end - 1.2, max(pl["start"] + .5, first[o["cue"]] + V0)), "until": end, "l": o["left_label_ar"], "r": o["right_label_ar"]}] if o else []})
    t0 = time.time(); pic = look.render_picture(S, burst, store.path("picture.mp4")); D = pic["duration"]; ident = identity.check_picture(store.path("picture.mp4"), pic["scenes"], burst, pic["iris"]); need(ident["passed"], "IDENTITY", "; ".join(ident["issues"])); labels = []
    for x in pic["scenes"]:
        for g in x["overlays"]: m, y = g["geo"]; z = (y - 275) * 1.5; labels += [{"at": g["at"] + .3, "until": g["until"] - .1, "text": g["l"], "x": max(200, (m - 200) * 1.5), "y": z, "colour": "&H1A94FF&"}, {"at": g["at"] + .3, "until": g["until"] - .1, "text": g["r"], "x": min(880, (m + 87) * 1.5), "y": z, "colour": "&HFFB84A&"}]
    caps = sound.captions(V["cues"], W, [p["reveal_phrase_ar"], *(p.get("emphasis_phrases_ar") or [])], V0, V["speech_end"]); sound.ass(caps, labels, pic["iris"], D, store.path("captions.ass"))
    sound.bed(D, burst, pic["iris"], [s["start"] for s in S[1:]], store.path("bed.wav")); mixs = [{**s, "used": i["clip_seconds_used"]} for s, i in zip(S, pic["scenes"])]; sound.mix(store.path("picture.mp4"), store.path("voice.wav"), store.path("bed.wav"), store.path("captions.ass"), mixs, pic["iris"], D, V0, store.path("final.mp4"))
    qa = final_qa(store.path("final.mp4"), D, caps, p, pic, V); qa["render_seconds"] = round(time.time() - t0, 1); need(qa["passed"], "FINAL_QA", "; ".join(qa["issues"])); store.put("final.mp4", "final-sheet.jpg")
    out = {"video_url": store.url("final.mp4"), "video_sha256": sha(store.path("final.mp4")), "sheet_url": store.url("final-sheet.jpg"), "duration_seconds": round(D, 2), "burst_at": round(burst, 2), "qa": qa, "identity": ident, "cost_usd": {"voice": V["cost_usd"], "visuals": R["visual_cost_usd"], "render": 0, "total": round(V["cost_usd"] + R["visual_cost_usd"], 4)}, "status": "AWAITING_FINAL_HUMAN_REVIEW", "autopublish": False}; store.save("final.json", out); return out
def final_qa(path, D, caps, p, pic, V):
    q = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path], capture_output=True, text=True, check=True).stdout); v = next(s for s in q["streams"] if s["codec_type"] == "video"); aud = [s for s in q["streams"] if s["codec_type"] == "audio"]; dur = float(q["format"]["duration"])
    e = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-vf", f"trim=0:{pic['iris']:.2f},blackdetect=d=0.25:pic_th=0.98,freezedetect=n=0.0015:d=1.2", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr; lu = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", e)[-1]); pk = float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", e)[-1])
    clean = lambda s: re.sub("[^\u0621-\u064a0-9]", "", sound.bare(s)); same = clean("".join(c["text"] for c in caps)) == clean(p["voiceover_ar"])
    I = [m for bad, m in (((v["width"], v["height"]) != (1080, 1920), "wrong frame size"), (abs(dur - D) > .12, "length differs from the timeline"), (not aud, "no sound"), (not -16.5 <= lu <= -12.5, f"loudness {lu}"), (pk > -.3, f"peak {pk}"), ("black_start" in e, "black frames inside the story"), ("freeze_start" in e, "frozen picture"), (not same, "captions differ from the script"), (any(c["until"] - c["at"] < .12 for c in caps), "a caption flashes too fast"), (dur > 95, "too long")) if bad]
    c = cv2.VideoCapture(path); T = []
    for t in np.linspace(.6, D - .6, 12): c.set(cv2.CAP_PROP_POS_MSEC, t * 1000); ok, f = c.read(); T.append(cv2.resize(f, (252, 448), interpolation=cv2.INTER_AREA) if ok else np.zeros((448, 252, 3), np.uint8))
    cv2.imwrite(os.path.join(os.path.dirname(path), "final-sheet.jpg"), np.vstack([np.hstack(T[:6]), np.hstack(T[6:])]), [cv2.IMWRITE_JPEG_QUALITY, 85]); return {"passed": not I, "issues": I, "warnings": [f"dot weak in scene {i + 1}" for i, s in enumerate(pic["scenes"]) if s["dot_coverage"] < .6 and p["scenes"][i]["dot"].get("presence", "lead") == "lead"], "loudness_lufs": lu, "peak_dbfs": pk, "captions": len(caps), "scenes": pic["scenes"]}

STAGES = {"voice": stage_voice, "clips": stage_clips, "render": stage_render}
def run(job, store):
    try: check_job(job); r = STAGES[job["stage"]](job, store); return {"status": "success", "result": r}
    except Stop as e: return {"status": "failed", "error_code": e.code, "error": str(e)}
    except Exception as e: traceback.print_exc(); return {"status": "failed", "error_code": "INTERNAL", "error": type(e).__name__ + " in stage " + str(job.get("stage"))}
def main():
    ev = json.load(open(os.environ["GITHUB_EVENT_PATH"])).get("inputs") or {}; url = ev.get("resume_url", "none"); t = time.time()
    try: job = json.loads(ev["payload"])
    except Exception: job = {}
    for x in (url, str(job.get("nonce", ""))):
        if len(x) > 6: print("::add-mask::" + x)
    jid = str(job.get("job_id", "invalid")); ok = re.fullmatch(r"[a-z0-9][a-z0-9-]{5,60}", jid); out = run(job, Store(jid, "work", os.environ["GITHUB_REPOSITORY"])) if ok else {"status": "failed", "error_code": "CONTRACT", "error": "unreadable payload"}
    out.update(contract=CONTRACT, job_id=jid, stage=job.get("stage"), nonce=job.get("nonce"), mode=job.get("mode"), seconds=round(time.time() - t, 1), run_url=f"https://github.com/{os.environ['GITHUB_REPOSITORY']}/actions/runs/{os.environ['GITHUB_RUN_ID']}")
    print(json.dumps({k: out.get(k) for k in ("status", "stage", "mode", "seconds", "error_code", "error")}, ensure_ascii=False))
    tk = str(job.get("ticket", ""))
    if ok and re.fullmatch("[a-f0-9]{16,40}", tk):                             # n8n watches the job page for this file, so it can show a countdown
        for i in range(4):
            try: Store(jid, "work", os.environ["GITHUB_REPOSITORY"]).save(f"out-{tk}.json", out); break
            except Exception as e: print("result upload retry", type(e).__name__); time.sleep(5 * (i + 1))
    if url != "none":
        need(re.match(r"https://[a-z0-9.-]+\.n8n\.cloud/", url), "CONTRACT", "callback must be an n8n cloud address")
        for i in range(5):
            try: urllib.request.urlopen(urllib.request.Request(url, data=json.dumps(out).encode(), headers={"Content-Type": "application/json", "User-Agent": "dot-engine"}), timeout=60).read(); break
            except Exception as e: print("callback retry", type(e).__name__); time.sleep(5 * (i + 1))
    sys.exit(out["status"] != "success")
if __name__ == "__main__": main()
