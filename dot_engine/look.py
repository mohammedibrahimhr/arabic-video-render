"""The Hidden Dot look: dot tracking, black-and-white grade, colour burst, dot-fill cuts, overlays, end card."""
import multiprocessing, os, shutil, subprocess
import cv2, numpy as np
import endcard
from PIL import Image, ImageDraw
W, H, FPS = 720, 1280, 24
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
OR = np.array([26, 148, 255], np.float32); BLUE = np.array([255, 176, 40], np.float32); DARKOR = np.array([20, 140, 255], np.float32)
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def dist(p): return np.hypot(xx - p[0], yy - p[1])

# ---------- tracking: best smooth path through all candidates (no manual keyframes)
def _candidates(f):
    s = cv2.resize(f, (W // 2, H // 2), interpolation=cv2.INTER_AREA); h = cv2.cvtColor(s, cv2.COLOR_BGR2HSV)
    orange = cv2.inRange(h, (3, 90, 190), (32, 255, 255)); hot = cv2.inRange(h, (0, 0, 236), (180, 120, 255))
    halo = cv2.boxFilter((cv2.inRange(h, (3, 110, 70), (26, 255, 255)) > 0).astype(np.float32), -1, (61, 61))
    out = []
    k = np.ones((5, 5), np.uint8)
    for m, kind in ((orange, 0), (cv2.bitwise_or(orange, hot), 1), (hot, 2)):
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, k); n, l, st, ce = cv2.connectedComponentsWithStats(m); dt = cv2.distanceTransform(m, cv2.DIST_L2, 5)
        for i in range(1, n):
            x, y, w, hh, a = st[i]
            if a < 45 or a > 14000: continue
            sub = np.where(l[y:y + hh, x:x + w] == i, dt[y:y + hh, x:x + w], 0); r = float(sub.max()); full = min(1, np.pi * r * r / a)
            if full < .1 or r < 3: continue               # comet-shaped streaks still count, long smears do not
            if full > .6: cx, cy = ce[i]; r = np.sqrt(a / np.pi)
            else: yx = np.argwhere(sub > r * .92).mean(0); cx, cy = x + yx[1], y + yx[0]
            iy, ix = min(H // 2 - 1, int(cy)), min(W // 2 - 1, int(cx)); hv = float(halo[iy, ix])
            if kind == 2 and hv < .05: continue            # a white blob only counts inside an orange halo
            R = int(r * 1.5) + 1; px = h[max(0, iy - R):iy + R + 1, max(0, ix - R):ix + R + 1].reshape(-1, 3)
            pure = float(((px[:, 0] >= 4) & (px[:, 0] <= 17) & (px[:, 1] > 165) & (px[:, 2] > 120)).mean())   # brand orange, not lamp yellow
            score = 2.6 * full + 1.3 * min(1, r / 14) + 1.6 * min(1, hv * 2) - .25 * kind - 2.2 * (1 - min(1, pure * 4)) + .5
            out.append((score, cx * 2, cy * 2, r * 2))
    return sorted(out, reverse=True)[:9]
def track(F):
    """-> array [x, y, radius, confidence] per frame."""
    MISS = 1.3; n = len(F); C = [_candidates(f) for f in F]
    cost = [[0.0]]; back = [[-1]]; nodes = [[(None, 0)] + [(c, 0) for c in C[0]]]
    cost[0] = [MISS] + [4.2 - c[0] for c in C[0]]; back[0] = [-1] * len(cost[0])
    last = [None] + [c for c in C[0]]; gap = [1] + [0] * len(C[0]); hist = [(last, gap)]
    for t in range(1, n):
        cc, bb, ll, gg = [], [], [], []; pl, pg = hist[-1]; pc = cost[-1]
        j = int(np.argmin(pc)); cc.append(pc[j] + MISS); bb.append(j); ll.append(pl[j]); gg.append(pg[j] + 1)
        for c in C[t]:
            best = None
            for i, q in enumerate(pl):
                if q is None: tr = .2
                else:
                    d = np.hypot(c[1] - q[1], c[2] - q[2]); reach = 46 + 5 * min(pg[i], 14)
                    tr = .9 * (d / reach) ** 2 + .8 * abs(np.log((c[3] + 4) / (q[3] + 4)))
                    tr = min(tr, 60)
                v = pc[i] + tr
                if best is None or v < best[0]: best = (v, i)
            cc.append(best[0] + 4.2 - c[0]); bb.append(best[1]); ll.append(c); gg.append(0)
        cost.append(cc); back.append(bb); hist.append((ll, gg))
    k = int(np.argmin(cost[-1])); path = [None] * n
    for t in range(n - 1, -1, -1):
        path[t] = C[t][k - 1] if k > 0 else None; k = back[t][k]
    ix = [i for i, p in enumerate(path) if p]
    if len(ix) < 3: return np.tile(np.array([[W / 2, H * .5, 30, 0.]]), (n, 1)), 0.0
    P = np.array([np.interp(range(n), ix, [path[i][j] for i in ix]) for j in (1, 2, 3)] + [[1. if p else 0. for p in path]]).T
    pad = np.pad(P[:, 2], 6, mode="edge"); P[:, 2] = [np.median(pad[i:i + 13]) for i in range(n)]
    for j in range(4): P[:, j] = cv2.GaussianBlur(P[:, j].reshape(-1, 1), (1, 5), 0).ravel()
    return P, len(ix) / n

def parallel(fn, jobs, limit, workers=None):
    """Fresh processes, never forked: a fork after OpenCV has started its threads can hang for good. Always ends within `limit` seconds."""
    with multiprocessing.get_context("spawn").Pool(workers or min(4, os.cpu_count() or 2)) as pool: return pool.map_async(fn, jobs, chunksize=1).get(timeout=limit)

# ---------- grade
_g = np.array([min(255, max(0, ((i / 255 - .02) * 1.2)) ** .92 * 255) for i in range(256)], np.uint8)
def mono(f): g = cv2.LUT(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), _g); return cv2.merge([g, g, g]).astype(np.float32)
def rich(f):
    l = cv2.cvtColor(f.astype(np.float32) / 255, cv2.COLOR_BGR2LAB); L = l[..., 0]; w = ss(5, 45, L) * (1 - ss(70, 98, L))
    l[..., 1] = l[..., 1] * 1.45 + 2.5 * w; l[..., 2] = l[..., 2] * 1.45 + 9 * w; l[..., 0] = np.clip(L * 1.14 + 1.5, 0, 100)
    return np.clip(cv2.cvtColor(l, cv2.COLOR_LAB2BGR), 0, 1) * 255
def fill(im, p, r): a = (1 - ss(r - 3, r + 3, dist(p)))[..., None]; return im * (1 - a) + OR * a
def _mask(f, p):
    h = cv2.cvtColor(f, cv2.COLOR_BGR2HSV).astype(np.float32); d = dist(p)
    m = ss(1, 5, h[..., 0]) * (1 - ss(28, 36, h[..., 0])) * ss(80, 150, h[..., 1]) * ss(50, 120, h[..., 2])
    m *= 1 - ss(p[2] * 3 + 50, p[2] * 4 + 130, d); m = np.maximum(m, (1 - ss(p[2] * .8, p[2] * 1.05, d)) * p[3])
    return cv2.GaussianBlur(m, (0, 0), 2)[..., None]
def bw(f, p):
    """Black and white everywhere except the dot and its glow. A blown-out white dot is tinted back to brand orange."""
    m = _mask(f, p); o = mono(f) * (1 - m) + f.astype(np.float32) * m
    x, y, r = int(np.clip(p[0], 2, W - 3)), int(np.clip(p[1], 2, H - 3)), max(3, int(p[2] * .5))
    core = f[max(0, y - r):y + r, max(0, x - r):x + r]
    if p[3] > .3 and core.size and cv2.cvtColor(core, cv2.COLOR_BGR2HSV)[..., 1].mean() < 120:
        w = ((1 - ss(p[2] * 1.02, p[2] * 1.35, dist(p))) * p[3])[..., None]; g = o.mean(axis=2, keepdims=True) / 255
        o = o * (1 - w) + w * np.clip(OR * (.62 + .5 * g) + np.array([90, 70, 0], np.float32) * np.clip(g - .75, 0, 1) * 2.2, 0, 255)
    return o
def burst(f, p, j):
    r = 40 + 1550 * ss(0, 1, j / 22)
    if r >= 1550: return rich(f)
    d = dist(p); a = (1 - ss(r - 150, r, d))[..., None]; o = bw(f, p) * (1 - a) + rich(f) * a
    return o + np.exp(-((d - r + 55) / 42) ** 2)[..., None] * (1 - j / 24) * np.array([70, 150, 255], np.float32) * .8

# ---------- the dot never leaves: where the generated clip lost it, the same dot is drawn along its own path
KEEP_GAP = 5; KEEP_FADE = 5; KEEP_R = 26
def regain(P, F):
    """The tracker lets go when the dot races. A large orange ball that really travels through the gap is the dot itself, so follow it and never draw a second one. Lamps stay put and are ignored."""
    n = len(P); seen = P[:, 3] > .5; C = {}
    for k in np.flatnonzero(~seen):
        c = next((c for c in _candidates(F[k]) if c[0] > 2.3 and c[3] >= 24), None)
        if c: C[k] = c
    runs = []
    for k in sorted(C): (runs[-1].append(k) if runs and k - runs[-1][-1] <= 3 else runs.append([k]))
    got = [k for q in runs if len(q) >= 4 and max(np.hypot(C[a][1] - C[q[0]][1], C[a][2] - C[q[0]][2]) for a in q) >= 60 for k in range(q[0], q[-1] + 1)]
    if not got: return P
    Q = P.copy(); keepk = sorted(set(np.flatnonzero(seen)) | {k for k in got if k in C}); val = np.array([Q[k, :3] if seen[k] else C[k][1:] for k in keepk])
    for j in range(3): Q[:, j] = np.interp(range(n), keepk, val[:, j])
    Q[got, 3] = 1; return Q
def guard(P):
    """-> (path, strength per frame). Strength is 0 where the clip's own dot is seen, 1 where it was lost for longer than KEEP_GAP frames."""
    n = len(P); seen = P[:, 3] > .5; lost = np.zeros(n); i = 0
    while i < n:
        if seen[i]: i += 1; continue
        j = i
        while j < n and not seen[j]: j += 1
        if j - i > KEEP_GAP: lost[i:j] = 1
        i = j
    if not lost.any(): return P, lost
    a = np.array([max((1 - max(0, abs(k - m)) / (KEEP_FADE + 1)) if lost[m] else 0 for m in range(max(0, k - KEEP_FADE), min(n, k + KEEP_FADE + 1))) for k in range(n)]); a = a * a * (3 - 2 * a)
    Q = P.copy(); t = np.arange(n) / FPS; sway = cv2.GaussianBlur(lost.reshape(-1, 1), (1, 25), 0).ravel()
    for j in (0, 1): g = cv2.GaussianBlur(P[:, j].reshape(-1, 1), (1, 21), 0).ravel(); Q[:, j] = P[:, j] * (1 - lost) + g * lost
    Q[:, 1] += np.sin(t * 2.1) * 7 * sway; Q[:, 0] += np.sin(t * 1.3 + 1) * 5 * sway; Q[:, 2] = np.where(lost > 0, np.maximum(P[:, 2], KEEP_R), P[:, 2]); Q[:, 2] = cv2.GaussianBlur(Q[:, 2].reshape(-1, 1), (1, 9), 0).ravel()
    return Q, a
def keep(o, p, a):
    """Draw the brand dot: bright heart, orange body, and a glow that lights what is around it."""
    if a < .01: return o
    d = dist(p); r = p[2]; lum = o.mean(axis=2, keepdims=True) / 255; near = np.exp(-(np.maximum(d - r, 0) / (r * 1.7)) ** 1.25)[..., None] * a
    o = o + OR * near * (.16 + .75 * lum); heart = np.exp(-(d / (r * .62)) ** 2)[..., None]; ball = np.clip(OR * (.93 + .07 * heart) + np.array([95, 75, 0], np.float32) * heart, 0, 255)
    m = ((1 - ss(r - 2.5, r + 2.5, d)) * a)[..., None]; return o * (1 - m) + ball * m

# ---------- overlays, anchored to where the dot really is
def forces_geometry(p):
    m = float(np.clip(p[0] + 153, 330, 560)); y = float(np.clip(p[1], 500, 630)); return m, y
def _arrow(x0, x1, y):
    S = 3; im = Image.new("L", (W * S, H * S), 0); k = 1 if x1 > x0 else -1; h, t = 46, 21
    ImageDraw.Draw(im).polygon([(a * S, b * S) for a, b in [(x0, y - t), (x1 - k * 52, y - t), (x1 - k * 52, y - h), (x1, y), (x1 - k * 52, y + h), (x1 - k * 52, y + t), (x0, y + t)]], fill=255)
    return np.asarray(im.resize((W, H), Image.LANCZOS), np.float32) / 255
class Forces:
    def __init__(s, p):
        m, y = forces_geometry(p); s.a = [(_arrow(W, m + 8, v), -1) for v in (y - 190, y + 190)] + [(_arrow(m - 238, m - 8, v), 1) for v in (y - 190, y + 190)]
    def draw(s, o, t):
        if t < 0: return o
        e = ss(0, .38, t); sh = np.sin(t * 46) * 5 * np.exp(-2.4 * max(0, t - .38)) * (t > .3)
        for m, k in s.a:
            a = cv2.warpAffine(m, np.float32([[1, 0, (-k * (1 - e) * 190) + sh], [0, 1, 0]]), (W, H)) * min(1, t * 5)
            g = cv2.resize(cv2.GaussianBlur(cv2.resize(a, (W // 4, H // 4)), (0, 0), 6), (W, H))[..., None]; c = BLUE if k < 0 else DARKOR
            o = o * (1 - .35 * g) + c * g * .35; o = o * (1 - cv2.dilate(a, np.ones((7, 7), np.uint8))[..., None] * .85); o = o * (1 - a[..., None]) + c * a[..., None]
        return o

# ---------- clip loading and retiming
def load(path, seconds):
    """Frames covering `seconds` of screen time. Longer clips are trimmed gently, shorter ones are motion-interpolated."""
    c = cv2.VideoCapture(path); fps = c.get(cv2.CAP_PROP_FPS) or 24; cnt = c.get(cv2.CAP_PROP_FRAME_COUNT); c.release()
    have = cnt / fps; rate = have / seconds; use = have if rate <= 1.25 else seconds * 1.25; flt = []
    if use < have: flt.append(f"trim=0:{use:.3f},setpts=PTS-STARTPTS")
    if use / seconds < .92: flt.append(f"setpts={seconds / use:.4f}*PTS,minterpolate=fps={FPS}:mi_mode=mci")
    flt.append(f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}")
    q = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-an", "-vf", ",".join(flt), "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE); F = []
    while True:
        b = q.stdout.read(W * H * 3)
        if len(b) < W * H * 3: break
        F.append(np.frombuffer(b, np.uint8).reshape(H, W, 3))
    q.wait()
    if not F: raise RuntimeError("clip did not decode: " + path)
    return F, use

# ---------- whole picture: scenes render in parallel, then join without re-encoding
def _writer(out, native=False):
    return subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920" if native else f"{W}x{H}", "-r", str(FPS), "-i", "-", "-vf", "null" if native else "scale=1080:1920:flags=lanczos,unsharp=5:5:0.45",
                             "-c:v", "libx264", "-crf", "14", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-threads", "2", out], stdin=subprocess.PIPE)
def _put(q, o): q.stdin.write(cv2.cvtColor(np.clip(o, 0, 255).astype(np.uint8), cv2.COLOR_BGR2RGB).tobytes())
def _close(q):
    q.stdin.close()
    if q.wait(): raise RuntimeError("picture encode failed")
N = 7
def _scene(job):
    s, ci, count, f0, f1, bf, seg = job; cv2.setNumThreads(1); F, used = load(s["path"], s["dur"]); P, cover = track(F); P, lost = guard(regain(P, F)); n = f1 - f0; ov = []; q = _writer(seg)
    for v in s.get("overlays") or []:
        k = min(len(F) - 1, max(0, round((v["at"] - s["start"]) * FPS))); g = {**v, "dot": [float(z) for z in P[k][:3]]}
        if v["type"] == "opposing_forces": g["obj"] = Forces(P[k]); g["geo"] = forces_geometry(P[k])
        ov.append(g)
    for i in range(n):
        k = min(len(F) - 1, round(i * (len(F) - 1) / max(1, n - 1))); f, p = F[k], P[k]; tot = f0 + i; now = tot / FPS
        if bf is None or tot < bf: o = bw(f, p)
        else: o = burst(f, p, tot - bf) if tot - bf < 24 else rich(f)
        o = keep(o, p, float(lost[k]))
        for g in ov:
            if "obj" in g and now < g["until"]: o = g["obj"].draw(o, now - g["at"])
        rr = max(8, p[2])
        if ci and i < N: o = fill(o, p, rr + 1450 * (1 - (i + 1) / N) ** 2.2)
        if ci < count - 1 and i >= n - N:
            t = (i - (n - N) + 1) / N; g = fill(o, p, rr * (1450 / rr) ** (t ** 1.2)); w = min(1, t * 3); o = o * (1 - w) + g * w
        _put(q, o)
    if ci == count - 1:                                    # the last scene irises into the dot, which lands on the i of Hidden
        L, lp = o, P[-1]; C = endcard.build()
        for i in range(1, 15): r = lp[2] * .97 + 1300 * (1 - i / 14) ** 2.4; _put(q, L * (1 - ss(r - 3, r + 3, dist(lp)))[..., None])
        c = _writer(seg + ".card.mp4", native=True)
        for i in range(1, endcard.FRAMES + 1): c.stdin.write(endcard.frame(C, i, (lp[0] * 1.5, lp[1] * 1.5), lp[2] * 1.5).tobytes())
        _close(c)
    _close(q)
    return {"start": f0 / FPS, "dur": n / FPS, "clip_seconds_used": round(used, 3), "dot_coverage": round(cover, 3), "dot_redrawn": round(float((lost > .5).mean()), 3), "dot_max_jump": round(float(np.hypot(*np.diff(P[:, :2], axis=0).T).max()), 1),
            "overlays": [{k: v for k, v in g.items() if k != "obj"} for g in ov]}
END_FRAMES = 14 + endcard.FRAMES
def render_picture(scenes, burst_at, out, workers=None):
    """scenes: [{path, start, dur, overlays:[{type, at, until, ...}]}]. burst_at: absolute seconds or None."""
    bf = None if burst_at is None else round(burst_at * FPS); jobs = []; f0 = 0; d = out + ".parts"; os.makedirs(d, exist_ok=True)
    for ci, s in enumerate(scenes):
        f1 = round((s["start"] + s["dur"]) * FPS); jobs.append((s, ci, len(scenes), f0, f1, bf, os.path.join(d, f"{ci:02d}.mp4"))); f0 = f1
    info = parallel(_scene, jobs, 1200, workers)
    with open(os.path.join(d, "l.txt"), "w") as fh: fh.write("".join(f"file '{os.path.abspath(j[6])}'\n" for j in jobs) + f"file '{os.path.abspath(jobs[-1][6])}.card.mp4'\n")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", os.path.join(d, "l.txt"), "-c", "copy", out], check=True); shutil.rmtree(d)
    return {"duration": (f0 + END_FRAMES) / FPS, "iris": f0 / FPS, "scenes": info}
