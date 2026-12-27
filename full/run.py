"""Video 3 with the dot's gags, run through the unchanged engine under its own job id."""
import json, os, subprocess, sys
sys.path.insert(0, "dot_engine")
import engine as E

def main():
    JOB = "live-tsunami-gags-1"
    store = E.Store(JOB, "work", os.environ["GITHUB_REPOSITORY"])
    def take(n): subprocess.run(["cp", "full/" + n, store.path(n)], check=True)
    if "voice.json" not in store.names():
        for n in ("voice.wav", "voice.json", "package.json", "s06-1.mp4", "s08-1.mp4", "ledger-s06-1.json", "ledger-s08-1.json"): take(n)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", store.path("voice.wav"), "-b:a", "128k", store.path("voice.mp3")], check=True)
        store.put("voice.wav", "voice.mp3", "voice.json", "package.json", "s06-1.mp4", "s08-1.mp4", "ledger-s06-1.json", "ledger-s08-1.json")
    stage = open("full/stage").read().strip()
    job = {"contract": E.CONTRACT, "job_id": JOB, "stage": stage, "mode": "live", "package": store.load("package.json")}
    if stage == "clips":
        job["authorization"] = {"approved": True, "scope": "clips", "max_usd": 2.30}
    else:
        R, V = store.load("clips.json"), store.load("voice.json")
        job["release"] = {"status": "RENDER_HANDOFF_APPROVED", "audio_sha256": V["audio_sha256"],
                          "asset_sha256": [R["scenes"][str(i + 1)]["sha256"] for i in range(len(R["scenes"]))]}
    out = E.run(job, store)
    print(json.dumps({k: v for k, v in out.items() if k == "status" or k.startswith("error")}, ensure_ascii=False))
    if out["status"] != "success": sys.exit(1)

if __name__ == "__main__":
    main()
