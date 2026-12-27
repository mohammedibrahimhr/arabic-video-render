"""One replacement line for the dot (beach gag). Paid once; a rerun never pays again."""
import os, subprocess, sys, time
sys.path.insert(0, "dot_engine")
import engine as E

TAG = "gag-line-float"
if subprocess.run(["gh", "release", "view", TAG], capture_output=True).returncode == 0:
    sys.exit("line already made; not paying twice")
fal = E.Fal(os.environ["FAL_API_KEY"].strip())
v = fal.submit(E.TTS, {"prompt": "حد يديني عوامة بسرعة!", "voice": "Leda", "style_instructions":
    "Native Cairene Egyptian Arabic. A light, playful female cartoon character, running in a funny panic, fast and breathless. Read the exact script with no added words."})
end = time.time() + 600
while fal.status(v) != "COMPLETED":
    if time.time() > end: sys.exit("timeout " + v["request_id"])
    time.sleep(5)
fal.download(fal.result(v)["audio"]["url"], "line.raw")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "line.raw", "-b:a", "128k", "line.mp3"], check=True)
subprocess.run(["gh", "release", "create", TAG, "line.mp3", "--title", TAG, "--notes", "One line only.", "--prerelease",
                "--target", os.environ["GITHUB_SHA"]], check=True)
