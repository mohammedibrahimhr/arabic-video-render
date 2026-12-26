"""One paid clip, submitted once, never retried. 15 s x $0.08 worst case = $1.20."""
import json, os, time, urllib.request, urllib.error
H = {"Authorization": "Key " + os.environ["FAL_API_KEY"].strip(), "Content-Type": "application/json"}
here = os.path.dirname(os.path.abspath(__file__)); out = os.path.join(here, "out"); os.makedirs(out, exist_ok=True)
def call(url, body=None, hdr=H, t=120):
    with urllib.request.urlopen(urllib.request.Request(url, data=json.dumps(body).encode() if body else None, headers=hdr), timeout=t) as f: return f.read()
SEC = 15; assert SEC * 0.08 <= 1.25
rep = {"seconds": SEC}
try:
    sub = json.loads(call("https://queue.fal.run/meta/muse-video-2/text-to-video",
        {"prompt": open(os.path.join(here, "prompt.txt")).read(), "duration": SEC, "resolution": "720p", "aspect_ratio": "9:16"}))
    rep["request_id"] = sub["request_id"]; print(rep)
    end = time.time() + 1500
    while time.time() < end:
        try: st = json.loads(call(sub["status_url"])).get("status")
        except urllib.error.HTTPError as e:
            if e.code < 500: raise
            st = None
        if st == "COMPLETED": break
        time.sleep(6)
    url = json.loads(call(sub["response_url"]))["video"]["url"]
    open(os.path.join(out, "dot_raw.mp4"), "wb").write(call(url, hdr={"User-Agent": "Mozilla/5.0"}, t=300)); rep["ok"] = True
except urllib.error.HTTPError as e: rep["error"] = f"{e.code} {e.read()[:500].decode(errors='replace')}"
except Exception as e: rep["error"] = repr(e)
print(rep); json.dump(rep, open(os.path.join(out, "report.json"), "w"), indent=1)
