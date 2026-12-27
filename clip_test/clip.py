"""One-off test of the squash gag (video 3, scene 6). One paid clip; a rerun never pays again."""
import os, subprocess, sys, time
sys.path.insert(0, "dot_engine")
import engine as E

TAG, CAP, SECONDS = "gag-beach-dot", 0.40, 7
PROMPT = (
 "Cinematic footage, vertical framing, one single unbroken continuous shot with no cuts, at a sunny sandy beach. The hero is one small round glowing orange ball character with a soft warm inner light, "
 "two big expressive cartoon eyes and one small cartoon mouth, no arms, no legs, no nose, no hair. Its face stays turned to the camera. It is the only orange object. "
 "Comic cartoon acting for the ball only, everything else realistic. "
 "Second 0 to 2: the ball bobs happily on the sea close to the beach, eyes half closed, relaxing. "
 "Second 2 to 3: a huge tall wave rises behind it, it looks back and its eyes go enormous. "
 "Second 3 to 7: it shoots out of the water onto the sand and races up the empty beach toward the camera, bouncing fast, mouth wide open shouting, the big wave behind it. "
 "No people, no crash, no damage, no text, no logos, no speech, no music.")

if subprocess.run(["gh", "release", "view", TAG], capture_output=True).returncode == 0:
    sys.exit("test already made; not paying twice")
fal = E.Fal(os.environ["FAL_API_KEY"].strip())
price, unit = fal.price(E.MUSE)
cost = price * SECONDS
if unit != "seconds" or cost > CAP:
    sys.exit(f"price {price}/{unit} is above the approved cap; nothing bought")
print("cost_usd", round(cost, 4))
r = fal.submit(E.MUSE, {"prompt": PROMPT, "duration": SECONDS, "resolution": "720p", "aspect_ratio": "9:16"})
end = time.time() + 1500
while fal.status(r) != "COMPLETED":
    if time.time() > end: sys.exit("timeout; request " + r["request_id"])
    time.sleep(5)
fal.download(fal.result(r)["video"]["url"], "clip.mp4")
v = fal.submit(E.TTS, {"prompt": "يا جماعة، الحقوني! هاتولي عوامة بسرعة!", "voice": "Leda", "style_instructions":
    "Native Cairene Egyptian Arabic. A light, playful female cartoon character, running in a funny panic, fast and breathless. Read the exact script with no added words."})
while fal.status(v) != "COMPLETED":
    if time.time() > end: sys.exit("timeout voice " + v["request_id"])
    time.sleep(5)
fal.download(fal.result(v)["audio"]["url"], "line.raw")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "line.raw", "-b:a", "128k", "line.mp3"], check=True)
subprocess.run(["gh", "release", "create", TAG, "clip.mp4", "line.mp3", "--title", TAG, "--notes", f"Gag test only. Cost about ${cost:.2f}.", "--prerelease",
                "--target", os.environ["GITHUB_SHA"]], check=True)
