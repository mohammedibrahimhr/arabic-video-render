"""The science gate. No live stage of a film starts until films/<film>/facts.json passes. python kit/facts.py <film>
facts.json: script_sha256 (python kit/facts.py <film> --sha), claims, no_claim, second_review.
claim: {"cues":[7], "claim":"...", "verdict":"مؤكد" or "حساب", "danger":true when a viewer could be hurt, "sources":["https://..."], "calculation":"...", "limit":"what must not be said"}
no_claim: {"1":"why this line states no fact"}. second_review: {"by":"...","date":"...","tried_to_refute":["..."],"passed":true}
It proves that every line was reviewed and sourced. It cannot judge whether a source really says it: that is the reviewer's work."""
import hashlib, json, os, re, sys
from urllib.parse import urlparse
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sha = lambda p: hashlib.sha256(p["voiceover_ar"].encode()).hexdigest()
site = lambda u: ".".join((urlparse(u).hostname or "").split(".")[-2:])
def problems(name):
    d = os.path.join(ROOT, "films", name); p = json.load(open(os.path.join(d, "package.json"))); C = {c["id"]: c["text_ar"] for c in p["cues"]}; f = os.path.join(d, "facts.json")
    if not os.path.exists(f): return ["there is no facts.json: the script was not checked"]
    F = json.load(open(f)); bad = []; seen = []
    if F.get("script_sha256") != sha(p): bad.append("the script changed after the check; check it again")
    for i, c in enumerate(F.get("claims") or [], 1):
        t = f"claim {i} (lines {c.get('cues')})"; seen += c.get("cues") or []; S = [u for u in c.get("sources") or [] if re.match(r"https://\S+\.\S+", str(u))]
        if c.get("verdict") not in ("مؤكد", "حساب"): bad.append(f"{t}: not confirmed ({c.get('verdict')})")
        if not str(c.get("claim", "")).strip(): bad.append(f"{t}: says nothing")
        if not S: bad.append(f"{t}: no source")
        if c.get("danger") and len({site(u) for u in S}) < 2: bad.append(f"{t}: a safety claim needs two sources from different sites")
        if c.get("verdict") == "حساب" and not c.get("calculation"): bad.append(f"{t}: the calculation is not written")
    for k, why in (F.get("no_claim") or {}).items():
        seen.append(int(k))
        if not str(why).strip(): bad.append(f"line {k}: no reason why it states no fact")
        if re.search(r"[0-9٠-٩]", C.get(int(k), "")): bad.append(f"line {k}: has a number, so it needs a source")
    bad += [f"line {k} was not checked: {C[k]}" for k in C if k not in seen] + [f"line {k} is not in the script" for k in sorted(set(seen) - set(C))]
    r = F.get("second_review") or {}
    if not (r.get("passed") is True and r.get("by") and r.get("date") and r.get("tried_to_refute")): bad.append("the second review, which tries to prove the script wrong, is missing or not passed")
    return bad
if __name__ == "__main__":
    if "--sha" in sys.argv: print(sha(json.load(open(os.path.join(ROOT, "films", sys.argv[1], "package.json"))))); sys.exit()
    b = problems(sys.argv[1]); print(json.dumps({"science_gate": "passed" if not b else "STOPPED", "problems": b}, ensure_ascii=False, indent=1)); sys.exit(bool(b))
