"""بوابة المراجعة لقناة «والباقي لغز». No film is recorded or rendered until films/<film>/facts.json passes. Free.
python mystery/facts.py <film>          the gate
python mystery/facts.py <film> --sha    the fingerprint of the reviewed text
python mystery/facts.py <film> --new    writes an empty facts.json to fill

facts.json
 story_sha256  fingerprint of script + title + badge, taken after the review
 stamp         "حصلت بجد" | "مكتوبة في التاريخ" | "أسطورة"  (same words as the story bank)
 framing       lines that tell the viewer who tells the story, or that it is a legend. Needed for the last two stamps
 mystery       {"state":"مفتوح"|"اتحلّ", "sources":[...], "explanation":[lines], "still_unknown":"..."}
 claims        {"lines":[7], "claim":"...", "verdict":"مؤكد"|"رواية"|"تفسير"|"حساب", "sources":[...], "told_by":"...", "calculation":"...", "danger":true, "limit":"..."}
 no_claim      {"21":"why this line states no fact"}
 second_review {"by","date","tried_to_refute":[...],"sources":[...],"passed":true}
It proves that every line was reviewed and sourced. It cannot judge whether a source really says it: that is the reviewer's work."""
import hashlib, json, os, re, sys
from urllib.parse import urlparse
HERE = os.path.dirname(os.path.abspath(__file__))
STAMPS = ("حصلت بجد", "مكتوبة في التاريخ", "أسطورة"); VERDICTS = ("مؤكد", "رواية", "تفسير", "حساب")
TELLS = "كتب|حكاي|حكوا|حكى|بيقول|قالوا|رواي|مؤرخ|مخطوط|أسطور|اسطور|خراف"          # says who tells it
LEGEND = "أسطور|اسطور|خراف|بيحكوا|بيقولوا|حكاية شعبية|حكاية قديمة"
HEDGE = "تفسير|بيقول|ممكن|غالب|احتمال|يمكن|رأي|شايف|نظري|بيرجّح|بيرجح"
SOLVED = "اللغز اتحل|اتحل اللغز|حلّينا|حلينا اللغز|السر طلع|الحقيقة طلعت|اتكشف السر|كشفنا السر|عرفنا الحقيقة|الإجابة هي|السبب الحقيقي"
NUMBER = r"[0-9٠-٩]|(?:^|\s)(?:مية|ميت|ألف|آلاف|مليون|ملايين)(?:\s|$)"
plain = lambda t: re.sub("[\u064b-\u0652\u0640]", "", t)
has = lambda pat, t: re.search(plain(pat), plain(t))
site = lambda u: (urlparse(u).hostname or "").removeprefix("www.")
links = lambda x: [u for u in (x or {}).get("sources") or [] if re.fullmatch(r"https://[^\s/]+\.[^\s/]+\S*", str(u))]
def text(d):
    c = json.load(open(d + "/cues.json", encoding="utf8")); f = json.load(open(d + "/film.json", encoding="utf8")); return [x[0] for x in c], f
def sha(d):
    c, f = text(d); return hashlib.sha256(json.dumps([c, f.get("title"), f.get("badge")], ensure_ascii=False).encode()).hexdigest()
def problems(d):
    lines, f = text(d); L = dict(enumerate(lines, 1)); p = d + "/facts.json"
    if not os.path.exists(p): return ["there is no facts.json: the story was not reviewed"]
    F = json.load(open(p, encoding="utf8")); bad = []; seen = []; say = lambda ks: " ".join(L.get(k, "") for k in ks or [])
    if F.get("story_sha256") != sha(d): bad.append("the script, title or badge changed after the review; review it again")
    for i, c in enumerate(F.get("claims") or [], 1):
        ks = c.get("lines") or []; t = f"claim {i} (lines {ks})"; seen += ks; S = links(c); v = c.get("verdict")
        if not ks: bad.append(f"{t}: names no line")
        if v not in VERDICTS: bad.append(f"{t}: not confirmed ({v})")
        if not str(c.get("claim", "")).strip(): bad.append(f"{t}: says nothing")
        if not S: bad.append(f"{t}: no source")
        if v == "رواية" and not str(c.get("told_by", "")).strip(): bad.append(f"{t}: does not name who tells it")
        if v == "تفسير" and not has(HEDGE, say(ks)): bad.append(f"{t}: a theory is told as a fact")
        if v == "حساب" and not c.get("calculation"): bad.append(f"{t}: the calculation is not written")
        if c.get("danger") and len({site(u) for u in S}) < 2: bad.append(f"{t}: a safety claim needs two sources from different sites")
    for k, why in (F.get("no_claim") or {}).items():
        k = int(k); seen.append(k)
        if not str(why).strip(): bad.append(f"line {k}: no reason why it states no fact")
        if re.search(NUMBER, L.get(k, "")): bad.append(f"line {k}: has a number, so it needs a source")
    bad += [f"line {k} was not reviewed: {L[k]}" for k in L if k not in seen] + [f"line {k} is not in the script" for k in sorted(set(seen) - set(L))]
    # a legend is never told as a true event
    st = F.get("stamp"); fr = say(F.get("framing")); told = any(c.get("verdict") == "رواية" for c in F.get("claims") or [])
    if st not in STAMPS: bad.append(f"no story stamp; use one of: {'، '.join(STAMPS)}")
    if st == "أسطورة" and not has(LEGEND, fr): bad.append("this is a legend and no framing line tells the viewer so")
    if st == "مكتوبة في التاريخ" and not has(TELLS, fr): bad.append("no framing line tells the viewer who wrote the story")
    if st == "حصلت بجد" and told and not has(TELLS, fr): bad.append("part of this story is only told by someone, and no framing line says who")
    if st in STAMPS[1:] and F.get("framing") and min(F["framing"]) > max(2, len(L) // 3): bad.append("the viewer learns too late that this is a told story; say it in the first third")
    if st == "أسطورة" and has("حصلت بجد|قصة حقيقية", " ".join(lines + [f.get("title") or ""] + (f.get("badge") or []))): bad.append("a legend is called a true story")
    # open stays open, solved is not hidden
    m = F.get("mystery") or {}; ex = m.get("explanation") or []
    if m.get("state") not in ("مفتوح", "اتحلّ"): bad.append("mystery.state must be مفتوح or اتحلّ")
    if not links(m): bad.append("the state of the mystery has no source")
    if m.get("state") == "مفتوح":
        for k in L:
            if has(SOLVED, L[k]): bad.append(f"line {k}: says the mystery is solved, and it is still open")
        if has(SOLVED, f.get("title") or ""): bad.append("the title says the mystery is solved, and it is still open")
        if ex and not has(HEDGE, say(ex)): bad.append("the explanation is told as certain, and the mystery is still open")
    if not say(ex).strip(): bad.append("the script does not tell the best known explanation (mystery.explanation)")
    if not str(m.get("still_unknown", "")).strip(): bad.append("mystery.still_unknown is empty: what is the mystery that is left?")
    r = F.get("second_review") or {}; first = {u for c in F.get("claims") or [] for u in links(c)}
    if not (r.get("passed") is True and r.get("by") and r.get("date") and r.get("tried_to_refute")): bad.append("the second review, which tries to prove the story wrong, is missing or not passed")
    elif not set(links(r)) - first: bad.append("the second review needs a source that the first review did not use")
    return bad
def new(d):
    p = d + "/facts.json"; assert not os.path.exists(p), "facts.json is already there"; lines, _ = text(d)
    json.dump({"story_sha256": "", "stamp": "", "framing": [], "mystery": {"state": "", "sources": [], "explanation": [], "still_unknown": ""},
               "claims": [{"lines": [i], "text": t, "claim": "", "verdict": "", "sources": []} for i, t in enumerate(lines, 1)], "no_claim": {},
               "second_review": {"by": "", "date": "", "tried_to_refute": [], "sources": [], "passed": False}}, open(p, "w", encoding="utf8"), ensure_ascii=False, indent=1); print("wrote", p)
if __name__ == "__main__":
    assert re.fullmatch(r"[a-z0-9-]+", sys.argv[1]), "bad film name"; d = f"{HERE}/films/{sys.argv[1]}"
    if "--sha" in sys.argv: print(sha(d)); sys.exit()
    if "--new" in sys.argv: new(d); sys.exit()
    b = problems(d); print(json.dumps({"story_gate": "STOPPED" if b else "passed", "problems": b}, ensure_ascii=False, indent=1)); sys.exit(bool(b))
