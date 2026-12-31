"""والباقي لغز: one command makes a film from its folder.  python mystery/engine.py <film> [voice|render|check]   |   python mystery/engine.py lock "version" "note"
voice  : records the approved script with the channel's narrator (paid, capped by film.json voice.max_usd, never twice)
render : timing, drawing, music, narrator, name on top, closing. Free.
check  : script rules, the story review (facts.py) and the identity lock. Free."""
import hashlib, json, os, re, shutil, subprocess, sys, time, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); FPS = 30; LEAD = .25; TAIL = 1.5
EP = "google/gemini-3.8-flash-tts"; NARRATOR = "Enceladus"; HARD_CAP = .10
STYLE = ("Native Cairene Egyptian Arabic, spoken everyday dialect, never formal Arabic. Pronounce every written jeem as the hard Egyptian g. "
         "Intimate storyteller telling a strange true mystery to young adults late at night: quiet and curious at first, tension rising, "
         "a real pause at every ellipsis, and a direct personal challenge in the last lines. A younger male, close to the microphone, suspenseful. "
         "Natural lively pace, not slow. Read the exact script with no added words. ")
LOCKED = ["draw/lib.js", "draw/page.html", "draw/render.mjs", "instruments.py", "master.py", "sound.py", "closing/watermark.png", "closing/ending.mp4", "closing/ending.wav", "closing/logo.jpg"]
sh = lambda *a, **k: subprocess.run(list(a), check=True, **k)
def parts():
    d = {f: hashlib.sha256(open(os.path.join(HERE, f), "rb").read()).hexdigest()[:16] for f in LOCKED}
    d["narrator"] = hashlib.sha256((NARRATOR + STYLE).encode()).hexdigest()[:16]; return d
def changed():
    ok = json.load(open(HERE + "/identity.json"))["parts"]; now = parts(); return sorted(k for k in set(ok) | set(now) if ok.get(k) != now.get(k))
def load(name):
    assert re.fullmatch(r"[a-z0-9-]+", name), "bad film name"; d = f"{HERE}/films/{name}"; return d, json.load(open(d + "/film.json")), json.load(open(d + "/cues.json"))
def spoken(f, t):
    for a, b in f.get("say", {}).items(): t = t.replace(a, b)
    return t
def gate(name):
    """The story review (facts.py). Every stage stops here first, before any purchase."""
    import facts
    b = facts.problems(f"{HERE}/films/{name}"); assert not b, "story gate STOPPED: " + " | ".join(b)
def check(name):
    import facts
    d, f, cues = load(name); bad = changed(); text = " ".join(c[0] for c in cues); n = len(text.split()); issues = []
    if bad: issues.append("identity changed without approval: " + ", ".join(bad))
    if not 110 <= n <= 170: issues.append(f"{n} words; the channel's films are 110 to 170")
    if not cues[-1][0].rstrip().endswith("؟"): issues.append("the last line must ask the viewer a question")
    if f["voice"]["name"] != NARRATOR: issues.append("wrong narrator")
    if not os.path.exists(d + "/sources.md"): issues.append("sources.md is missing")
    scenes = {c[1] for c in cues} | {s["new"] for s in f.get("split", [])} | {"cold"}; js = open(d + "/scenes.js").read()
    issues += ["story gate: " + b for b in facts.problems(d)]
    miss = [s for s in scenes if f"S.{s}=" not in js]
    if miss: issues.append("scenes not drawn: " + ", ".join(sorted(miss)))
    print(json.dumps({"film": name, "words": n, "issues": issues}, ensure_ascii=False)); return not issues
def voice(name):
    """One release per film keeps the recording; if it exists nothing is bought."""
    d, f, cues = load(name); gate(name); tag = f["voice"]["release"]; w = f"work/{name}"; os.makedirs(w, exist_ok=True); fn = f["voice"]["file"]; base = f"https://github.com/{os.environ.get('GITHUB_REPOSITORY', 'mohammedibrahimhr/arabic-video-render')}/releases/download/{tag}/"
    try:
        for e in (".wav", ".json"): urllib.request.urlretrieve(base + fn + e, f"{w}/{fn}{e}")
        print("voice: already recorded"); return
    except urllib.error.HTTPError as e:
        if e.code != 404: raise
    text = "\n".join(spoken(f, c[0]) for c in cues); cost = .05 * len(text) / 1000; cap = min(HARD_CAP, f["voice"].get("max_usd", 0)); print("voice cost usd", round(cost, 4), "cap", cap)
    assert f.get("script_approved") is True, "the owner has not approved this script"; assert cost <= cap, "over the approved cap; nothing bought"
    H = {"Authorization": "Key " + os.environ["FAL_API_KEY"].strip(), "Content-Type": "application/json"}
    def get(u, b=None):
        with urllib.request.urlopen(urllib.request.Request(u, data=json.dumps(b).encode() if b else None, headers=H), timeout=120) as r: return json.loads(r.read())
    sh("gh", "release", "create", tag, "--title", tag, "--notes", "Narration", "--prerelease", "--target", os.environ["GITHUB_SHA"])   # marks the purchase before it happens
    r = get("https://queue.fal.run/" + EP, {"prompt": text, "style_instructions": STYLE + f["voice"].get("extra", ""), "voice": NARRATOR}); end = time.time() + 600
    while get(r["status_url"]).get("status") != "COMPLETED":
        assert time.time() < end, "timeout " + r["request_id"]; time.sleep(4)
    urllib.request.urlretrieve(get(r["response_url"])["audio"]["url"], w + "/raw"); sh("ffmpeg", "-v", "error", "-y", "-i", w + "/raw", "-ar", "48000", "-ac", "1", f"{w}/{fn}.wav")
    import sound; json.dump(sound.recognise(f"{w}/{fn}.wav"), open(f"{w}/{fn}.json", "w"), ensure_ascii=False); sh("gh", "release", "upload", tag, f"{w}/{fn}.wav", f"{w}/{fn}.json")
def timing(d, f, cues, w):
    import sound as S
    v = f"{w}/{f['voice']['file']}"; sp = f["voice"]["speed"]; S.master(v + ".wav", w + "/voice.wav", sp); dur = S.seconds_of(w + "/voice.wav")
    o = subprocess.run(["ffmpeg", "-i", v + ".wav", "-af", "silencedetect=n=-50dB:d=0.05", "-f", "null", "-"], capture_output=True, text=True).stderr; off = 0
    if "silence_start: 0" in o or "silence_start: -" in o: off = max(0, float(o.split("silence_end: ")[1].split()[0]) - .05)
    heard = [[(a - off) / sp, (b - off) / sp, x] for a, b, x in json.load(open(v + ".json"))]
    a = S.align([{"id": i + 1, "text_ar": spoken(f, c[0])} for i, c in enumerate(cues)], heard, dur); assert a["match"] > .9, f"voice does not match the script: {a['match']}"
    for p, q in f.get("say", {}).items():                                  # "1978" is spoken as several words and shown as one
        q = q.split(); W = a["words"]; i = 0
        while len(q) > 1 and i + len(q) <= len(W):
            g = W[i:i + len(q)]
            if [S.letters(x["w"]) for x in g] == [S.letters(x) for x in q] and len({x["cue"] for x in g}) == 1: W[i:i + len(q)] = [{**g[0], "w": p + "".join(k for k in g[-1]["w"] if k in "،.…؟!:")}]
            i += 1
    for x in a["words"]:
        for p, q in f.get("say", {}).items():
            if " " not in q: x["w"] = x["w"].replace(q, p)
    caps = S.captions([{"id": i + 1} for i in range(len(cues))], a["words"], f["green"] + f["yellow"], LEAD, a["end"]); green = {S.letters(g) for g in f["green"]}
    for c in caps: c["key"] = ("g" if S.letters(c["text"]) in green else "y") if c["key"] else ""
    D = round(a["end"] + LEAD + TAIL, 2); sc = []; at = lambda t: round(t + LEAD - .12, 3)
    for (_, n), c in zip(cues, a["cues"]):
        if not sc or sc[-1]["n"] != n: sc.append({"n": n, "at": 0 if not sc else at(c["start"])})
    sc[0]["at"] = f["cold_open"]; sc.insert(0, {"n": "cold", "at": 0})
    for s in f.get("split", []):
        k = [x["n"] for x in sc].index(s["scene"]); t = at(a["cues"][s["at_cue"] - 1]["start"]) if "at_cue" in s else at(next(x for x in a["words"] if x["w"].startswith(s["at_word"]))["at"])
        if s["where"] == "before": sc.insert(k, {"n": s["new"], "at": sc[k]["at"]}); sc[k + 1]["at"] = t
        else: sc.insert(k + 1, {"n": s["new"], "at": t})
    for i, s in enumerate(sc):
        s["end"] = sc[i + 1]["at"] if i + 1 < len(sc) else D
        if s["n"] in f["wipe"]: s["wipe"] = f["wipe"][s["n"]]
    open(w + "/time.js", "w").write(f"const DUR={D},SC={json.dumps(sc)},CAPS={json.dumps(caps, ensure_ascii=False)};"); json.dump({"dur": D, "sc": sc, "lead": LEAD, "words": a["words"]}, open(w + "/time.json", "w"), ensure_ascii=False); return D
def render(name):
    assert not changed(), "identity changed without approval: " + ", ".join(changed()); d, f, cues = load(name); gate(name); w = os.path.abspath(f"work/{name}"); voice(name)
    for x in ("lib.js", "page.html", "render.mjs"): shutil.copy(f"{HERE}/draw/{x}", w)
    shutil.copy(d + "/scenes.js", w); open(w + "/film.js", "w").write("const FILM=" + json.dumps({"badge": f.get("badge")}, ensure_ascii=False) + ";")
    if not os.path.exists(w + "/node_modules"): open(w + "/package.json", "w").write('{"type":"module"}'); sh("npm", "i", "--silent", "playwright-core@1", "@fontsource/baloo-bhaijaan-2@5", cwd=w)
    D = timing(d, f, cues, w); n = int(D * FPS); k = max(1, min(4, os.cpu_count() or 2)); cut = [n * i // k for i in range(k + 1)]
    P = [subprocess.Popen(["node", "render.mjs", str(cut[i]), str(cut[i + 1]), f"part{i}.mp4"], cwd=w) for i in range(k)]; assert not any([p.wait() for p in P]), "drawing failed"
    open(w + "/parts.txt", "w").write("".join(f"file part{i}.mp4\n" for i in range(k))); sh("ffmpeg", "-v", "error", "-y", "-f", "concat", "-i", "parts.txt", "-c", "copy", "body.mp4", cwd=w)
    src = "\n".join(open(p, encoding="utf8").read() for p in (HERE + "/instruments.py", d + "/score.py", HERE + "/master.py")); open(w + "/music_run.py", "w").write(src); sh(sys.executable, "music_run.py", cwd=w, env={**os.environ, "VCSL": os.environ.get("VCSL", "/home/claude/vcsl")})
    B = n / FPS; C = HERE + "/closing/"; marks = f["watermark"]; inp = []; fc = ""; last = "0:v"
    for i, m in enumerate(marks):
        inp += ["-loop", "1", "-framerate", "30", "-i", C + "watermark.png"]; fc += f"[{i + 2}]format=rgba,fade=in:st={m['from']}:d=0.3:alpha=1,fade=out:st={m['to'] - .5 if i == len(marks) - 1 else m['to'] - .25}:d={.5 if i == len(marks) - 1 else .25}:alpha=1,trim=duration={m['to'] + .1}[w{i}];[{last}][w{i}]overlay=(W-w)/2:{m['y']}-h/2:eof_action=pass[x{i}];"; last = f"x{i}"
    j = len(marks) + 2; fc += f"[{last}]trim=duration={B},setpts=PTS-STARTPTS,format=yuv420p,setsar=1[v0];[{j}:v]format=yuv420p,setsar=1[v1];[1:a]apad,atrim=duration={B}[a0];[{j + 1}:a]aresample=48000[a1];[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]"
    sh("ffmpeg", "-v", "error", "-y", "-i", w + "/body.mp4", "-i", w + "/mix.m4a", *inp, "-i", C + "ending.mp4", "-i", C + "ending.wav", "-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-r", "30", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-maxrate", "12M", "-bufsize", "18M", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", w + "/final.mp4")
    import sound; print(json.dumps({"film": name, "seconds": sound.seconds_of(w + "/final.mp4"), "file": f"work/{name}/final.mp4"}))
if __name__ == "__main__":
    if sys.argv[1] == "lock":
        p = HERE + "/identity.json"; old = json.load(open(p)) if os.path.exists(p) else {"history": []}; assert old.get("version") != sys.argv[2], "use a new version name"
        json.dump({"version": sys.argv[2], "history": old["history"] + [{"version": sys.argv[2], "note": sys.argv[3]}], "parts": parts()}, open(p, "w"), ensure_ascii=False, indent=1); print("locked", sys.argv[2])
    else:
        c = sys.argv[2] if len(sys.argv) > 2 else "render"; r = {"voice": voice, "render": render, "check": check}[c](sys.argv[1]); sys.exit(1 if r is False else 0)
