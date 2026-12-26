"""One-off style test: 3 shots x 2 fal models. Each paid job is submitted once, never retried."""
import json, os, time, urllib.request, urllib.error
KEY = os.environ["FAL_API_KEY"].strip()
CAP = 1.50
HDR = {"Authorization": f"Key {KEY}", "Content-Type": "application/json"}
# usd = highest known price per second, so the cap holds even if a discount is not applied
MODELS = {
 "heygen": ("heygen/heygen-video/text-to-video", {"duration": 5, "resolution": "768p", "aspect_ratio": "9:16"}, 0.035),
 "muse": ("meta/muse-video-2/text-to-video", {"duration": 4, "resolution": "720p", "aspect_ratio": "9:16"}, 0.08),
}
here = os.path.dirname(os.path.abspath(__file__)); out = os.path.join(here, "out"); os.makedirs(out, exist_ok=True)
S = json.load(open(os.path.join(here, "shots.json")))
def call(url, body=None, hdr=HDR, timeout=120):
    r = urllib.request.Request(url, data=json.dumps(body).encode() if body else None, headers=hdr)
    with urllib.request.urlopen(r, timeout=timeout) as f: return f.read()
total = sum(3 * b["duration"] * p for _, b, p in MODELS.values())
print(f"worst-case cost ${total:.3f}, cap ${CAP}")
assert total <= CAP
jobs, report = [], []
for m, (ep, base, _) in MODELS.items():
    for name, text in S["shots"].items():
        rec = {"model": m, "shot": name, "seconds": base["duration"]}; report.append(rec)
        try:
            sub = json.loads(call(f"https://queue.fal.run/{ep}", {**base, "prompt": f"{S['style']} {text} {S['end']}"}))
            rec["request_id"] = sub["request_id"]; jobs.append((rec, sub, time.time()))
        except urllib.error.HTTPError as e:
            rec["error"] = f"{e.code} {e.read()[:400].decode(errors='replace')}"
            if e.code in (401, 402, 403): break
        except Exception as e: rec["error"] = repr(e)
        print(rec)
end = time.time() + 1500
while jobs and time.time() < end:
    for j in jobs[:]:
        rec, sub, t0 = j
        try:
            if json.loads(call(sub["status_url"])).get("status") != "COMPLETED": continue
            jobs.remove(j)
            url = json.loads(call(sub["response_url"]))["video"]["url"]
            f = f"{rec['model']}_{rec['shot']}.mp4"
            open(os.path.join(out, f), "wb").write(call(url, hdr={"User-Agent": "Mozilla/5.0"}, timeout=300))
            rec.update(file=f, wait_s=round(time.time() - t0))
        except urllib.error.HTTPError as e:
            rec["error"] = f"{e.code} {e.read()[:400].decode(errors='replace')}"
            if j in jobs and e.code < 500: jobs.remove(j)
        except Exception as e: rec["error"] = repr(e)
        print(rec)
    time.sleep(8)
for rec, *_ in jobs: rec["error"] = "timed out waiting"
json.dump(report, open(os.path.join(out, "report.json"), "w"), indent=1)
