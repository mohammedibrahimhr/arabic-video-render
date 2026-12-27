"""The Hidden Dot identity, locked. Every film the engine makes carries it, and any change to the approved look or sound is refused until the owner approves it.
Relock after an approved change, with a new version name: python dot_engine/identity.py relock "hidden-dot/2" "what changed and when he approved it" """
import hashlib, inspect, json, os, re, sys
import cv2, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); LOCK = os.path.join(HERE, "identity.json")
def parts():
    import endcard, engine, look, sound
    src = lambda *f: "".join(inspect.getsource(x) for x in f); fix = lambda *v: json.dumps([x.tolist() if hasattr(x, "tolist") else x for x in v])
    d = {"dot_colour_and_size": fix(look.OR, look.W, look.H, look.FPS) + src(look.fill),
         "dot_always_present": fix(look.KEEP_GAP, look.KEEP_FADE, look.KEEP_R) + src(look.regain, look.guard, look.keep),
         "dot_cuts_and_closing": fix(look.N, look.END_FRAMES) + src(look._scene, look.render_picture),
         "black_white_then_colour": src(look.mono, look.rich, look._mask, look.bw, look.burst),
         "sound_of_the_cuts": src(sound.bed, sound.mix), "caption_style": src(sound.ass),
         "narrator": fix(engine.VOICE_STYLE, engine.SPEED), "picture_style": fix(engine.STYLE, engine.LEAD, engine.END), "closing_card": src(endcard)}
    a = os.path.join(HERE, "assets"); h = hashlib.sha256()
    for f in sorted(os.listdir(a)): h.update(f.encode()); h.update(open(os.path.join(a, f), "rb").read())
    d["logo_fonts_and_closing_voice"] = h.hexdigest(); return {k: hashlib.sha256(v.encode()).hexdigest()[:16] for k, v in d.items()}
def lock(): return json.load(open(LOCK, encoding="utf8"))
def changed():
    """Names of the identity parts that differ from the approved ones."""
    now, ok = parts(), lock()["parts"]; return sorted(k for k in set(now) | set(ok) if now.get(k) != ok.get(k))
def check_picture(path, scenes, burst_at, iris):
    """Looks at the finished picture itself, before captions go on."""
    import look
    v = cv2.VideoCapture(path); total = int(v.get(7)); cuts = [round(s["start"] * look.FPS) for s in scenes[1:]]; good = 0
    def orange(k):
        v.set(cv2.CAP_PROP_POS_FRAMES, k); ok, f = v.read()
        return float((np.abs(cv2.resize(f, (27, 48), interpolation=cv2.INTER_AREA).astype(float) - look.OR).mean(axis=2) < 34).mean()) if ok else 0
    for k in cuts: good += max(orange(k - 1), orange(k)) > .9
    out = {"version": lock()["version"], "dot_cuts": good, "cuts": len(cuts), "colour_burst": burst_at is not None and 0 < burst_at < iris, "closing_card": abs(total - round(iris * look.FPS) - look.END_FRAMES) <= 1,
           "dot_redrawn": [s["dot_redrawn"] for s in scenes], "locked": not changed()}
    out["issues"] = [m for bad, m in ((good != len(cuts), f"only {good} of {len(cuts)} cuts are made by the dot"), (not out["colour_burst"], "no colour burst at the reveal"), (not out["closing_card"], "closing card missing"), (not out["locked"], "identity changed without approval: " + ", ".join(changed()))) if bad]
    out["passed"] = not out["issues"]; return out
if __name__ == "__main__":
    sys.path.insert(0, HERE)
    if len(sys.argv) == 4 and sys.argv[1] == "relock":
        assert re.fullmatch(r"hidden-dot/\d+", sys.argv[2]), "version must look like hidden-dot/2"; old = lock() if os.path.exists(LOCK) else {"history": []}
        assert old.get("version") != sys.argv[2], "use a new version name"
        json.dump({"version": sys.argv[2], "history": old["history"] + [{"version": sys.argv[2], "note": sys.argv[3]}], "parts": parts()}, open(LOCK, "w", encoding="utf8"), ensure_ascii=False, indent=1); print("locked", sys.argv[2])
    else: print("changed:", changed() or "nothing")
