"""Style test: the same 8 second heater shot on the engine's model and on Veo 3.1 Lite. Two paid clips at most; a rerun never pays again."""
import json, os, subprocess, sys, time, urllib.error
sys.path.insert(0, "dot_engine")
import engine as E
TAG, CAP, SEC, VEO = "style-test-heater", 0.60, 8, "fal-ai/veo3.1/lite"
PROMPT = open("style_test/prompt.txt", encoding="utf-8").read().strip()
JOBS = {"current": (E.MUSE, {"prompt": PROMPT, "duration": SEC, "resolution": "720p", "aspect_ratio": "9:16"}),
        "veo-lite": (VEO, {"prompt": PROMPT, "duration": "8s", "resolution": "720p", "aspect_ratio": "9:16", "generate_audio": False})}
JOBS.pop("current")  # its live price doubled to 0.08 a second, so it no longer fits the cap; compared with the paid heater clips instead
gh = lambda *a, **k: subprocess.run(["gh", "release", *a], capture_output=True, text=True, **k)
v = gh("view", TAG)
if v.returncode == 0: sys.exit("already started; not paying twice")
if "not found" not in v.stderr.lower(): sys.exit("cannot read state: " + v.stderr)
fal = E.Fal(os.environ["FAL_API_KEY"].strip()); cost = {}
for n, (ep, _) in JOBS.items():
    p, u = fal.price(ep); print("live price", n, p, u, flush=True)
    if not u.startswith("second"): sys.exit("price is not per second; nothing bought")
    cost[n] = round(p * SEC, 4)
print("total", sum(cost.values()), "cap", CAP, flush=True)
if sum(cost.values()) > CAP: sys.exit("above the approved cap; nothing bought")
L = {n: {"endpoint": JOBS[n][0], "listed_cost_usd": cost[n], "state": "INTENT"} for n in JOBS}
def save(): json.dump(L, open("ledger.json", "w"), indent=1)
save(); gh("create", TAG, "ledger.json", "--title", TAG, "--notes", "Style test only. Not published.", "--prerelease", "--target", os.environ["GITHUB_SHA"], check=True)
for n, (ep, body) in JOBS.items():
    try: L[n]["request"] = fal.submit(ep, body); L[n]["state"] = "SUBMITTED"
    except urllib.error.HTTPError as e: L[n].update(state=f"REFUSED {e.code}", error=e.read().decode()[:600]); print(n, L[n], flush=True)
save(); gh("upload", TAG, "ledger.json", "--clobber", check=True)
end = time.time() + 1500
for n in JOBS:
    if L[n]["state"] != "SUBMITTED": continue
    r = L[n]["request"]
    while fal.status(r) != "COMPLETED":
        if time.time() > end: sys.exit("timeout " + n)
        time.sleep(5)
    try: fal.download(fal.result(r)["video"]["url"], n + ".mp4"); L[n]["state"] = "DONE"; gh("upload", TAG, n + ".mp4", "--clobber", check=True)
    except urllib.error.HTTPError as e: L[n].update(state=f"FAILED {e.code}", error=e.read().decode()[:600])
    print(n, L[n]["state"], L[n].get("error", ""), flush=True)
save(); gh("upload", TAG, "ledger.json", "--clobber", check=True)
