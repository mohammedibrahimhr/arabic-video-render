"""Video 3 without the comedy: seven clips already paid for are reused, only scenes 6 and 8 are bought. Unchanged engine, own job id."""
import json, os, subprocess, sys
sys.path.insert(0, "dot_engine")
import engine as E

def main():
    JOB, OLD = "live-tsunami-clean-1", "https://github.com/mohammedibrahimhr/arabic-video-render/releases/download/dot-live-tsunami-gags-1/"
    store = E.Store(JOB, "work", os.environ["GITHUB_REPOSITORY"])
    if "voice.json" not in store.names():
        keep = [f"{a}s0{i}-1.{b}" for i in (1, 2, 3, 4, 5, 7, 9) for a, b in (("", "mp4"), ("ledger-", "json"))]
        for n in keep: subprocess.run(["curl", "-sfL", "--retry", "3", "-o", store.path(n), OLD + n], check=True)
        for n in ("voice.wav", "package.json", "voice.json"): subprocess.run(["cp", "full/" + n, store.path(n)], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", store.path("voice.wav"), "-b:a", "128k", store.path("voice.mp3")], check=True)
        store.put(*keep, "voice.wav", "voice.mp3", "package.json", "voice.json")
    # 1.64 USD of these clips was paid on 27 December. The owner approved up to 1.05 USD more on 28 December 2026.
    job = {"contract": E.CONTRACT, "job_id": JOB, "stage": "clips", "mode": "live", "package": store.load("package.json"),
           "authorization": {"approved": True, "scope": "clips", "max_usd": 2.69}, "retakes": json.load(open("full/retakes.json"))}
    out = E.run(job, store)
    print(json.dumps({k: v for k, v in out.items() if k == "status" or k.startswith("error")}, ensure_ascii=False))
    if out["status"] != "success": sys.exit(1)

if __name__ == "__main__":
    main()
