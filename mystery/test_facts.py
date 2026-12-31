"""Free proof that the story gate stops what it should. python mystery/test_facts.py"""
import copy, json, os, shutil, sys, tempfile
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); import facts
src = H + "/films/woolpit"; F0 = json.load(open(src + "/facts.json")); C0 = json.load(open(src + "/cues.json")); f0 = json.load(open(src + "/film.json")); ok = True
def case(name, edit, want):
    global ok; F, C, f = copy.deepcopy(F0), copy.deepcopy(C0), copy.deepcopy(f0); d = tempfile.mkdtemp(); keep = edit(F, C, f)
    for n, x in (("cues", C), ("film", f)): json.dump(x, open(f"{d}/{n}.json", "w"))
    if keep != "stale": F["story_sha256"] = facts.sha(d)
    if keep != "nofile": json.dump(F, open(d + "/facts.json", "w"))
    b = facts.problems(d); good = any(want in x for x in b) if want else not b; ok &= good; print("ok  " if good else "FAIL", name, "" if good else b); shutil.rmtree(d)
def line(C, k, t): C[k - 1][0] = t
case("Woolpit as published passes", lambda F, C, f: None, "")
case("no review file", lambda F, C, f: "nofile", "no facts.json")
case("one word changed after the review", lambda F, C, f: (line(C, 12, "الولد تعب، واختفى."), "stale")[1], "changed after")
case("title changed after the review", lambda F, C, f: (f.update(title="x"), "stale")[1], "changed after")
case("line without a source", lambda F, C, f: F["claims"][5].update(sources=[]), "no source")
case("line not reviewed", lambda F, C, f: F["claims"].pop(5) and None, "was not reviewed")
case("legend told as fact", lambda F, C, f: (F.update(stamp="أسطورة", framing=[4]), None)[1], "this is a legend")
case("legend called a true story", lambda F, C, f: (F.update(stamp="أسطورة"), line(C, 1, "دي أسطورة قديمة…"), f.update(badge=["قصة حقيقية"]), None)[-1], "called a true story")
case("legend said clearly passes", lambda F, C, f: (F.update(stamp="أسطورة"), line(C, 1, "أسطورة قديمة بتقول…"), None)[-1], "")
case("nobody says who wrote it", lambda F, C, f: F.update(framing=[4]), "who wrote")
case("open mystery called solved", lambda F, C, f: line(C, 20, "وأخيرًا اللغز اتحلّ."), "still open")
case("theory told as fact", lambda F, C, f: line(C, 19, "دول طفلين تايهين عندهم سوء تغذية."), "told as a fact")
case("no explanation told", lambda F, C, f: F["mystery"].update(explanation=[]), "best known explanation")
case("no second review", lambda F, C, f: F["second_review"].update(passed=False), "second review")
case("second review reuses the same sources", lambda F, C, f: F["second_review"].update(sources=F["claims"][0]["sources"]), "did not use")
case("number hidden as no claim", lambda F, C, f: line(C, 21, "بعد 300 سنة…"), "has a number")
case("safety claim with one source", lambda F, C, f: F["claims"][5].update(danger=True, sources=["https://a.com/1"]), "two sources")
sys.exit(not ok)
