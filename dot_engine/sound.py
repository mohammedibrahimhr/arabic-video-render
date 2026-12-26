"""Voice timing, captions and the sound bed."""
import difflib, json, os, re, subprocess, wave
import numpy as np
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets"); SR = 48000
DIAC = re.compile("[\u064b-\u065f\u0670]")
bare = lambda s: DIAC.sub("", s)
def letters(s): return re.sub("[إأآٱ]", "ا", re.sub("[^\u0621-\u064a]", "", bare(s))).replace("ة", "ه").replace("ى", "ي").replace("ؤ", "و").replace("ئ", "ي")
def seconds_of(path): return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True, check=True).stdout)

# ---------- voice
def master(raw, out, speed):
    """Final narration file: trimmed silence, chosen speed. Every timing below is measured on this exact file."""
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", f"silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.05,areverse,silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.1,areverse,atempo={speed}",
                    "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le", out], check=True)
def recognise(path):
    from faster_whisper import WhisperModel
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "s16le", "-ac", "1", "-ar", "16000", "-"], capture_output=True, check=True).stdout
    seg, _ = WhisperModel("large-v3-turbo", device="cpu", compute_type="int8").transcribe(np.frombuffer(pcm, np.int16).astype(np.float32) / 32768, language="ar", word_timestamps=True, initial_prompt="كلام بالعامية المصرية من فيديو علمي.")
    return [[x.start, x.end, x.word.strip()] for g in seg for x in g.words]
def align(cues, heard, duration):
    """Letter-level match of the locked script to what was actually said -> words, contiguous cues and a match score."""
    W = [{"w": w, "cue": c["id"]} for c in cues for w in c["text_ar"].split()]; a = "".join(letters(w["w"]) for w in W); b, bt = "", []
    for s, e, t in heard:
        z = letters(t); bt += [s + (e - s) * i / len(z) for i in range(len(z))]; b += z
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False); pa, pt = [], []
    for m in sm.get_matching_blocks():
        for i in range(m.size): pa.append(m.a + i); pt.append(bt[m.b + i])
    ratio = sm.ratio()
    if ratio < .5 or len(pa) < 10: return {"match": round(ratio, 3), "words": [], "cues": [], "missing": a, "end": 0}
    k = 0
    for w in W: n = len(letters(w["w"])); w["at"] = float(np.interp(k, pa, pt)); w["found"] = sum(1 for q in pa if k <= q < k + n) / max(1, n); k += n
    for i in range(1, len(W)): W[i]["at"] = max(W[i]["at"], W[i - 1]["at"] + .02)
    first = {}
    for w in W: first.setdefault(w["cue"], w["at"])
    ids = [c["id"] for c in cues]; st = [0.0] + [max(0, first[i]) for i in ids[1:]] + [duration]
    C = [{"id": c["id"], "text_ar": c["text_ar"], "start": round(st[i], 3), "end": round(st[i + 1], 3), "timing_source": "ACTUAL_AUDIO_ALIGNMENT"} for i, c in enumerate(cues)]
    unsure = [w["w"] for w in W if w["found"] < .34 and len(letters(w["w"])) > 2]
    return {"match": round(ratio, 3), "words": [{"w": w["w"], "cue": w["cue"], "at": round(w["at"], 3)} for w in W], "cues": C, "unsure_words": unsure, "end": round(max(e for _, e, _ in heard), 3)}

# ---------- captions
WEAK = set("في من على عن ان إن أن اللي مش ولا ما لا كل زي لو بس ده دي دول هو هي هم يا او أو لحد عشان بين قبل بعد مع ورا فوق تحت بنفس حوالي وكل وفي ومن وعلى واللي وبين لما لأن علشان غير كان كانت".split())
NUM = set("وعشرين وتلاتين وأربعين واربعين وخمسين وستين وسبعين وتمانين وتسعين ونص وربع وتلت".split())   # never split a spoken number
PUN = re.compile("[،؛:؟!.…]+$")
def split_cue(words, forced, lim=22, want=13):
    """Best places to break a cue into 1-4 word captions; never strands a connector at the end of a line."""
    n = len(words); best = [0] + [1e9] * n; prev = [0] * (n + 1)
    for j in range(1, n + 1):
        for i in range(max(0, j - 5), j):
            seg = words[i:j]; L = len(PUN.sub("", " ".join(seg)))
            if L > lim and j - i > 1: continue
            if any(PUN.search(w) for w in seg[:-1]) or any(i < c < j for f in forced for c in f) or any(f[0] < i < f[1] for f in forced): continue
            isf = (i, j) in forced; c = 0 if isf else ((L - want) / 4) ** 2 + (30 if j < n and PUN.sub("", seg[-1]) in WEAK and not PUN.search(seg[-1]) else 0) + (30 if j < n and PUN.sub("", words[j]) in NUM else 0) + (9 if L < 6 else 0) + 1.2
            if best[i] + c < best[j]: best[j] = best[i] + c; prev[j] = i
    if best[n] >= 1e9: return [(i, i + 1) for i in range(n)]
    out, j = [], n
    while j: out.append((prev[j], j)); j = prev[j]
    return out[::-1]
def find_phrase(words, phrase):
    p = [letters(x) for x in phrase.split()]; w = [letters(x) for x in words]
    for i in range(len(w) - len(p) + 1):
        if p and w[i:i + len(p)] == p: return (i, i + len(p))
    return None
def captions(cues, words, emphasis, v0, voice_end):
    out, by = [], {}
    for w in words: by.setdefault(w["cue"], []).append(w)
    for c in cues:
        W = by[c["id"]]; T = [w["w"] for w in W]; f = []
        for e in emphasis:
            s = find_phrase(T, e)
            if s and not any(s[0] < y and x < s[1] for x, y in f): f.append(s)
        for i, j in split_cue(T, f): out.append({"text": " ".join(T[i:j]), "at": W[i]["at"] + v0, "key": (i, j) in f})
    for i, c in enumerate(out): c["until"] = min(out[i + 1]["at"] if i + 1 < len(out) else voice_end + v0 + .15, c["at"] + 3.0)
    if out: out[0]["at"] = 0.0
    return out
ts = lambda t: f"{int(t // 3600)}:{int(t // 60 % 60):02d}:{t % 60:05.2f}"
def ass(caps, labels, iris, dur, path):
    F = "Style: %s,Cairo ExtraBold,%d,%s,%s,&H00101010,&H90000000,0,0,0,0,100,100,0,0,1,%d,3,%d,50,50,%d,-1\n"; w, o = "&H00FFFFFF", "&H001A94FF"
    h = "[Script Info]\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 2\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
    h += F % ("S", 136, w, w, 8, 2, 440) + F % ("K", 160, o, o, 9, 2, 430) + F % ("T", 96, w, w, 7, 5, 10) + "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"; ev = []
    clean = lambda s: re.sub(r"[{}\\\n]", "", s)
    for c in caps:
        x = re.sub("[،؛:.…]+$", "", clean(c["text"])); size = (160 if c["key"] else 136); lim = 15 if c["key"] else 21; fs = int(size * min(1, lim / max(1, len(x))))
        ev.append(f"Dialogue: 0,{ts(c['at'])},{ts(max(c['until'], c['at'] + .2))},{'K' if c['key'] else 'S'},,0,0,0,,{{\\fs{fs}\\fad(60,0)\\fscx90\\fscy90\\t(0,110,\\fscx100\\fscy100)}}\u200f{x}")
    for l in labels: ev.append(f"Dialogue: 1,{ts(l['at'])},{ts(l['until'])},T,,0,0,0,,{{\\an5\\pos({l['x']:.0f},{l['y']:.0f})\\1c{l['colour']}\\fad(150,80)}}\u200f{clean(l['text'])}")
    q = lambda x: iris + .55 + x / 1.1
    for a, b, s, y, out, x in ((q(0), q(1.5), "S", 1010, 0, "كل حاجة حواليك"), (q(1.5), q(3.6), "S", 1010, 120, "فيها نقطة مستخبية"), (q(3.7), dur - .1, "K", 1010, 200, "تابعنا"), (q(4.62), dur - .1, "S", 1190, 200, "نوريهالك")):
        ev.append(f"Dialogue: 1,{ts(a)},{ts(b)},{s},,0,0,0,,{{\\an5\\pos(540,{y})\\fad(90,{out})}}\u200f{x}")
    open(path, "w").write(h + "\n".join(ev) + "\n")

# ---------- sound bed: synthesised, so there is no music licence to manage
def bed(D, burst, iris, cuts, path):
    t = np.arange(int(D * SR)) / SR; rng = np.random.default_rng(3); B = burst if burst is not None else iris * .55
    S = lambda f, p=0: np.sin(2 * np.pi * f * t + p)
    def sm(a, b): x = np.clip((t - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
    dark = sum(S(f + d) * g for f, g in ((55, .5), (82.4, .28), (110, .22), (130.8, .12)) for d in (-.25, .3)) * (.75 + .25 * S(.11))
    warm = sum(S(f + d) * g for f, g in ((65.4, .42), (98, .3), (130.8, .24), (164.8, .2), (196, .16), (246.9, .1)) for d in (-.3, .35)); pul = np.zeros_like(t)
    for k in np.arange(0, iris, 60 / 92):
        if B - 1.3 < k < B: continue
        i = int(k * SR); x = np.arange(min(int(.3 * SR), len(t) - i)) / SR; pul[i:i + len(x)] += np.sin(2 * np.pi * (52 * x + 14 * (1 - np.exp(-18 * x)) / 18)) * np.exp(-13 * x) * (.55 if k < B else .42)
    n = int(SR / 1800); c = np.cumsum(np.concatenate([[0], rng.standard_normal(len(t))])); air = np.concatenate([(c[n:] - c[:-n]) / n, np.zeros(n - 1)]) * 3
    m = dark * .11 * (1 - sm(B - .1, B + .3)) * (1 - .75 * sm(B - 1.3, B - .9)) + warm * .12 * sm(B, B + .6) * (1 - sm(D - 1.1, D)) + pul * .33 + air * np.clip((t - (B - 1.6)) / 1.6, 0, 1) ** 3 * (t < B) * .22
    pos = lambda d, y: np.where(d > 0, y, 0)
    for k in cuts: d = t - k; m += air * np.exp(-(d / .13) ** 2) * .16 + pos(d, np.sin(2 * np.pi * 50 * d) * np.exp(-7 * np.maximum(d, 0))) * .22
    for k, g in ((B, .75), (iris + .55, .3)): d = np.maximum(t - k, 0); m += pos(t - k, np.sin(2 * np.pi * (38 * d + 22 * (1 - np.exp(-6 * d)) / 6)) * np.exp(-2.2 * d)) * g
    for f, g, o in ((783.99, .07, .72), (1174.66, .07, .9), (1567.98, .09, 1.08), (2349.3, .03, 1.08)): d = np.maximum(t - iris - o, 0); m += pos(t - iris - o, np.sin(2 * np.pi * f * d) * np.exp(-3.2 * d)) * g
    m *= .8 / np.abs(m).max(); w = wave.open(path, "wb"); w.setparams((1, 2, SR, 0, "NONE", "")); w.writeframes((m * 32767).astype("<i2").tobytes()); w.close()
def has_audio(p): return bool(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", p], capture_output=True, text=True).stdout.strip())
def mix(video, voice, music, assfile, scenes, iris, D, v0, out):
    inp = ["-i", video, "-i", voice, "-i", music, "-i", os.path.join(A, "cta.wav")]; fc, am, i = "", "", 4
    for s in scenes:
        if not has_audio(s["path"]): continue
        te = max(.5, min(2, s["used"] / s["dur"])); inp += ["-i", s["path"]]; am += f"[n{i}]"
        fc += f"[{i}:a]atrim=0:{s['used']:.3f},asetpts=PTS-STARTPTS,atempo={te:.4f},afade=t=in:d=0.12,afade=t=out:st={max(0, s['dur'] - .25):.3f}:d=0.25,aresample=48000,adelay={int(s['start'] * 1000)}:all=1[n{i}];"; i += 1
    if am: fc += f"{am}amix={i - 4}:normalize=0:duration=longest,volume=0.42,apad,atrim=0:{D}[nat];[2:a]volume=0.55[mu];[nat][mu]amix=2:normalize=0[bed];"
    else: fc += "[2:a]volume=0.55[bed];"
    fc += f"[3:a]aresample=48000,atempo=1.1,adelay={int((iris + .55) * 1000)}:all=1[w2];[1:a]aresample=48000,adelay={int(v0 * 1000)}:all=1[w1];[w1][w2]amix=2:normalize=0:duration=longest,highpass=f=70,equalizer=f=3200:t=q:w=1.2:g=2.5,acompressor=threshold=-20dB:ratio=3:attack=8:release=120:makeup=2,apad,atrim=0:{D},asplit[v1][v2];"
    fc += "[bed][v2]sidechaincompress=threshold=0.03:ratio=5:attack=20:release=350[duck];[duck][v1]amix=2:normalize=0,loudnorm=I=-14:TP=-1.2:LRA=9,aresample=48000,aformat=channel_layouts=stereo[ao];" + f"[0:v]ass={assfile}:fontsdir={A}[vo]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inp, "-filter_complex", fc, "-map", "[vo]", "-map", "[ao]", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-t", f"{D:.3f}", out], check=True)
