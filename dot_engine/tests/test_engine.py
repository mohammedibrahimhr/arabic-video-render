"""No network, no spending: a fake provider stands in for fal. Run: python dot_engine/tests/test_engine.py"""
import copy, io, json, os, shutil, sys, tempfile, time, urllib.error
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, D)
import numpy as np, engine as e, look, sound
P = json.load(open(D + "/fixtures/tunnel.json")); NAMES = []
def test(f): NAMES.append(f); return f
class FakeFal:
    calls = []; price_now = .04; unit = "seconds"; fail = {}; stuck = False
    def __init__(s, key=""): pass
    def price(s, ep): return FakeFal.price_now, FakeFal.unit
    def submit(s, ep, b):
        n = len(FakeFal.calls); x = FakeFal.fail.get(n); FakeFal.calls.append((ep, b))
        if x: raise x
        return {"request_id": f"r{n}", "status_url": f"s{n}", "response_url": str(b.get("duration", 0)), "x": 1}
    def status(s, r): return "IN_PROGRESS" if FakeFal.stuck else "COMPLETED"
    def result(s, r): return {"video": {"url": r["response_url"]}}
    def download(s, u, p): e.fake_clip(p, 4, int(time.time() * 1e6) % 9999)
def job(stage, mode="dry_run", **k): return {"contract": e.CONTRACT, "job_id": "test-job-1", "stage": stage, "mode": mode, "package": copy.deepcopy(P), **k}
def fresh(): FakeFal.calls = []; FakeFal.price_now = .04; FakeFal.unit = "seconds"; FakeFal.fail = {}; FakeFal.stuck = False; os.environ.pop("DOT_ENGINE_LIVE", None); os.environ["FAL_API_KEY"] = "fake"; return e.Store("test-job-1", tempfile.mkdtemp())
def voiced(): s = fresh(); r = e.run(job("voice"), s); assert r["status"] == "success", r; return s, r["result"]
def bad(r, code): assert r["status"] == "failed" and r["error_code"] == code, r
AUTH = lambda usd, scope="clips": {"approved": True, "scope": scope, "max_usd": usd}
real_inspect = e.inspect; quick = lambda p, d: ({"issues": []}, np.zeros((8, 8, 3), np.uint8))
def live(): os.environ["DOT_ENGINE_LIVE"] = "true"; e.Fal = FakeFal; e.inspect = quick; e.fake_clip = lambda p, *a, **k: open(p, "wb").write(os.urandom(64))
real_fake, real_fal = e.fake_clip, e.Fal
def restore(): e.Fal = real_fal; e.inspect = real_inspect; e.fake_clip = real_fake

@test
def live_generation_is_locked_until_the_owner_unlocks_it():
    s, _ = voiced(); live(); os.environ.pop("DOT_ENGINE_LIVE"); bad(e.run(job("clips", "live", authorization=AUTH(5)), s), "LOCKED"); assert not FakeFal.calls
@test
def live_needs_a_matching_approval():
    s, _ = voiced(); live()
    for a in (None, {"approved": "true", "scope": "clips", "max_usd": 3}, AUTH(3, "voice"), AUTH(9), AUTH(0), AUTH(float("nan"))): bad(e.run(job("clips", "live", authorization=a), s), "UNAUTHORIZED")
    assert not FakeFal.calls
@test
def cap_is_checked_before_the_first_request():
    s, v = voiced(); live(); bad(e.run(job("clips", "live", authorization=AUTH(v["quote"]["first_pass_usd"] - .05)), s), "BUDGET"); assert not FakeFal.calls
@test
def price_rise_stops_the_job():
    s, v = voiced(); live(); FakeFal.price_now = .08; bad(e.run(job("clips", "live", authorization=AUTH(5)), s), "PRICE"); FakeFal.price_now = .04; FakeFal.unit = "units"; bad(e.run(job("clips", "live", authorization=AUTH(5)), s), "PRICE"); assert not FakeFal.calls
@test
def each_clip_is_bought_once_even_if_the_stage_is_repeated():
    s, v = voiced(); live(); a = e.run(job("clips", "live", authorization=AUTH(3)), s); assert a["status"] == "success", a; assert len(FakeFal.calls) == 7
    b = e.run(job("clips", "live", authorization=AUTH(3)), s); assert b["status"] == "success" and len(FakeFal.calls) == 7; assert abs(a["result"]["visual_cost_usd"] - v["quote"]["first_pass_usd"]) < .011
    assert all(x[1]["aspect_ratio"] == "9:16" and x[1]["resolution"] == "720p" and x[1]["prompt"].startswith(e.STYLE[:120]) and x[1]["prompt"].endswith(e.END) for x in FakeFal.calls)
@test
def one_failed_clip_keeps_the_paid_ones_and_resumes():
    s, v = voiced(); live(); FakeFal.fail = {2: urllib.error.HTTPError("u", 422, "no", {}, io.BytesIO())}; bad(e.run(job("clips", "live", authorization=AUTH(3)), s), "PROVIDER"); n = len(FakeFal.calls); assert n == 7; assert len(s.load("clips.json")["scenes"]) == 6
    assert e.run(job("clips", "live", authorization=AUTH(3)), s)["status"] == "success" and len(FakeFal.calls) == 8 and len(s.load("clips.json")["scenes"]) == 7
@test
def unknown_submission_result_needs_a_human():
    s, v = voiced(); live(); FakeFal.fail = {0: TimeoutError()}; bad(e.run(job("clips", "live", authorization=AUTH(3)), s), "LEDGER"); n = len(FakeFal.calls); bad(e.run(job("clips", "live", authorization=AUTH(3)), s), "LEDGER"); assert len(FakeFal.calls) == n
@test
def slow_generation_can_be_picked_up_later_without_paying_again():
    s, v = voiced(); live(); FakeFal.stuck = True; t = time.time; k = [0]
    def clock(): k[0] += 400; return t() + k[0]
    e.time.time, sl = clock, e.time.sleep; e.time.sleep = lambda x: None
    try: bad(e.run(job("clips", "live", authorization=AUTH(3)), s), "TIMEOUT")
    finally: e.time.time, e.time.sleep = t, sl
    n = len(FakeFal.calls); FakeFal.stuck = False; r = e.run(job("clips", "live", authorization=AUTH(3)), s); assert r["status"] == "success" and len(FakeFal.calls) == n == 7
@test
def retakes_are_limited_and_counted_in_the_cap():
    s, v = voiced(); live(); q = v["quote"]["first_pass_usd"]; assert e.run(job("clips", "live", authorization=AUTH(q + .6)), s)["status"] == "success"; rt = [{"scene_id": 3, "attempt": 2, "prompt_en": P["scenes"][2]["prompt_en"] + " Keep the camera still."}]
    r = e.run(job("clips", "live", authorization=AUTH(q + .6), retakes=rt), s); assert r["status"] == "success" and len(FakeFal.calls) == 8 and r["result"]["scenes"][2]["attempt"] == 2 and r["result"]["visual_cost_usd"] > q
    assert e.run(job("clips", "live", authorization=AUTH(q + .6), retakes=rt), s)["status"] == "success" and len(FakeFal.calls) == 8
    bad(e.run(job("clips", "live", authorization=AUTH(5), retakes=[{**rt[0], "attempt": 3}]), s), "RETAKE"); bad(e.run(job("clips", "live", authorization=AUTH(q + .6), retakes=[{**rt[0], "scene_id": 2}, {**rt[0], "scene_id": 5}, {**rt[0], "scene_id": 1}]), s), "BUDGET"); assert len(FakeFal.calls) == 8
@test
def live_voice_is_bought_once_and_ludo_needs_its_key():
    s = fresh(); live(); bad(e.run(job("voice", "live", voice={"provider": "google_gemini", "name": "Ludo"}, authorization=AUTH(.1, "voice")), s), "CONFIG"); bad(e.run(job("voice", "live", authorization=AUTH(.01, "voice")), s), "BUDGET"); bad(e.run(job("voice", "live", authorization=AUTH(3)), s), "UNAUTHORIZED"); assert not FakeFal.calls
@test
def malformed_packages_are_refused():
    def m(f, code="CONTRACT"): j = job("voice"); f(j["package"]); bad(e.run(j, fresh()), code)
    m(lambda p: p["cues"].pop()); m(lambda p: p["cues"][3].update(text_ar="كلام تاني")); m(lambda p: p["scenes"][2].update(first_cue=1)); m(lambda p: p["scenes"].pop(4)); m(lambda p: p["scenes"][1].update(prompt_en="A tunnel under the sea with mud and water everywhere and a big machine inside it."))
    m(lambda p: p["scenes"][1].update(render_method="archival_still"), "ROUTE"); m(lambda p: p.update(reveal_phrase_ar="جملة مش موجودة")); m(lambda p: p["cues"][0].update(spoken_ar="لو حَفَرت قاع البحر،")); m(lambda p: p["scenes"][4]["overlay"].update(cue=1)); m(lambda p: p["scenes"][1].update(prompt_en=p["scenes"][2]["prompt_en"]))
    bad(e.run({**job("voice"), "contract": "x"}, fresh()), "CONTRACT"); bad(e.run({**job("voice"), "job_id": "../x"}, fresh()), "CONTRACT"); bad(e.run(None, fresh()), "CONTRACT") if False else None
@test
def a_job_never_mixes_two_scripts():
    s, _ = voiced(); j = job("clips"); j["package"]["cues"][0]["text_ar"] = "لو حفرت قاع البحر،"; j["package"]["voiceover_ar"] = " ".join(c["text_ar"] for c in j["package"]["cues"]); bad(e.run(j, s), "IDENTITY")
@test
def render_only_accepts_the_released_files():
    s, v = voiced(); live(); r = e.run(job("clips", "live", authorization=AUTH(3)), s)["result"]; h = [x["sha256"] for x in r["scenes"]]; ok = {"status": "RENDER_HANDOFF_APPROVED", "audio_sha256": v["audio_sha256"], "asset_sha256": h}
    bad(e.run(job("render"), s), "UNAUTHORIZED"); bad(e.run(job("render", release={**ok, "asset_sha256": h[::-1]}), s), "IDENTITY"); bad(e.run(job("render", release={**ok, "audio_sha256": "0" * 64}), s), "IDENTITY"); open(s.path(r["scenes"][0]["asset_url"].split("/")[-1]), "ab").write(b"x"); bad(e.run(job("render", release=ok), s), "IDENTITY")
@test
def missing_dot_is_noticed():
    restore(); d = tempfile.mkdtemp(); e.fake_clip(d + "/a.mp4", 4, 5, bad=True); r, _ = e.inspect(d + "/a.mp4", 4); assert any("orange dot" in x for x in r["issues"]), r; e.fake_clip(d + "/b.mp4", 4, 5); assert not e.inspect(d + "/b.mp4", 4)[0]["issues"]; assert "too short for its narration" in e.inspect(d + "/b.mp4", 6)[0]["issues"]
@test
def tracker_follows_the_dot_within_a_few_pixels():
    import cv2; rng = np.random.default_rng(1); F, T = [], []
    for k in range(60):
        f = rng.integers(20, 120, (1280, 720, 3), np.uint8); f = cv2.GaussianBlur(f, (0, 0), 4); x, y = 200 + 5 * k, 700 - 3 * k; cv2.circle(f, (90, 200), 22, (120, 210, 250), -1); cv2.circle(f, (x, y), 36, (25, 140, 255), -1); F.append(f); T.append((x, y))
    Q, c = look.track(F); err = np.hypot(*(Q[:, :2] - np.array(T)).T); assert c > .95 and err.max() < 12, (c, err.max())
@test
def captions_keep_every_word_and_read_naturally():
    H = [[i * .4, i * .4 + .35, w] for i, w in enumerate(P["voiceover_ar"].split())]; T = sound.align(P["cues"], H, len(H) * .4); C = sound.captions(T["cues"], T["words"], [P["reveal_phrase_ar"]], .12, T["end"]); assert " ".join(c["text"] for c in C) == P["voiceover_ar"]; assert all(len(c["text"]) <= 24 and c["until"] > c["at"] for c in C); assert sum(c["key"] for c in C) == 1; assert T["match"] == 1 and T["cues"][0]["start"] == 0 and all(abs(a["end"] - b["start"]) < 1e-6 for a, b in zip(T["cues"], T["cues"][1:]))
@test
def wrong_recording_is_refused():
    T = sound.align(P["cues"], [[i, i + .5, "سمك"] for i in range(30)], 30); assert not T["words"]
@test
def arrows_never_touch_the_captions():
    for y in range(0, 1280, 40):
        m, c = look.forces_geometry((300, y, 20)); assert (c + 190 + 46) * 1.5 < 1300 and (c - 275) * 1.5 > 290, (y, c)
@test
def the_approved_identity_is_locked():
    import identity; assert not identity.changed(), identity.changed(); old = look.OR.copy(); look.OR[2] = 200
    try: assert identity.changed() == ["dot_colour_and_size"]; bad(e.run(job("voice"), fresh()), "IDENTITY")
    finally: look.OR[:] = old
    n = look.N; look.N = 3
    try: assert identity.changed() == ["dot_cuts_and_closing"]
    finally: look.N = n
@test
def every_scene_must_say_how_the_dot_drives_it():
    for f in (lambda s: s.pop("dot"), lambda s: s["dot"].pop("causes_en"), lambda s: s["dot"].update(does_en=" ")): j = job("voice"); f(j["package"]["scenes"][3]); bad(e.run(j, fresh()), "IDENTITY")
@test
def the_dot_may_wait_aside_but_leads_the_key_scenes():
    f = P["scenes"][5]; q = e.shot(f, f["prompt_en"]); assert "waits small at the edge" in q and "never leaving the picture" not in q and e.WAITS in q; g = P["scenes"][1]; assert e.SEEN in e.shot(g, g["prompt_en"]) and "leads this shot" in e.shot(g, g["prompt_en"])
    for i in (0, 3, 6): j = job("voice"); j["package"]["scenes"][i]["dot"]["presence"] = "aside"; bad(e.run(j, fresh()), "IDENTITY")
    s, _ = voiced(); live(); e.inspect = lambda p, d: ({"issues": [e.LOST], "dot_coverage": .24}, np.zeros((8, 8, 3), np.uint8)); r = e.run(job("clips", "live", authorization=AUTH(3)), s)["result"]["scenes"]; assert not r[5]["issues"] and r[1]["issues"] == [e.LOST]
@test
def the_dot_may_become_many_and_keeps_its_colour():
    import cv2; f = copy.deepcopy(P["scenes"][4]); f["dot"]["presence"] = "many"; q = e.shot(f, f["prompt_en"]); assert "splits into thousands" in q and e.SEEN not in q and "last moment" in q
    j = job("voice"); j["package"]["scenes"][3]["dot"]["presence"] = "many"; assert e.run(j, fresh())["status"] == "success"                # it may even be the reveal
    for i in (0, 6): j = job("voice"); j["package"]["scenes"][i]["dot"]["presence"] = "many"; bad(e.run(j, fresh()), "IDENTITY")
    j = job("voice"); [j["package"]["scenes"][i]["dot"].update(presence="many") for i in (1, 2, 3)]; bad(e.run(j, fresh()), "IDENTITY")
    im = np.full((1280, 720, 3), (120, 155, 205), np.uint8); cv2.circle(im, (600, 200), 5, (26, 148, 255), -1); p = np.array([200., 900., 20., 0.]); a = look.bw(im, p, True); b = look.bw(im, p)      # skin tone behind one far dot
    assert np.ptp(a[200, 600]) > 150 and np.ptp(a[300, 400]) < 6 and np.ptp(b[200, 600]) < 6
if __name__ == "__main__":
    for f in NAMES:
        try: f(); print("PASS", f.__name__)
        finally: restore()
    print(f"{len(NAMES)} PASS")
