"""Free check before anything is paid: python kit/check.py <film>. Compares films/<film>/script.txt (the approved text) with the package, runs the engine's own rules and estimates length and cost."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, os.path.join(ROOT, "dot_engine"))
import engine as E, identity
d = os.path.join(ROOT, "films", sys.argv[1]); p = json.load(open(os.path.join(d, "package.json"))); s = " ".join(open(os.path.join(d, "script.txt")).read().split())
bad = []
if s != p["voiceover_ar"]: bad.append("the package text is not the approved script")
if identity.changed(): bad.append("the identity changed: " + ", ".join(identity.changed()))
try: E.check_job({"contract": E.CONTRACT, "job_id": "check-only", "stage": "voice", "mode": "dry_run", "package": p})
except E.Stop as e: bad.append(str(e))
w = len(s.split()); sec = w / 2.4; t = "\n".join(c.get("spoken_ar") or c["text_ar"] for c in p["cues"])
if w > 165: bad.append(f"{w} words is too long; aim for 130 to 160")
print(json.dumps({"ok": not bad, "problems": bad, "words": w, "about_seconds_of_voice": round(sec), "voice_usd": round(.05 * len(t) / 1000 + .01, 4), "clips_usd_first_pass_about": round(sec / 1.08 * .08 + .30, 2)}, ensure_ascii=False, indent=1)); sys.exit(bool(bad))
