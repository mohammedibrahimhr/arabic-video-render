"""One-off test of the squash gag (video 3, scene 6). One paid clip; a rerun never pays again."""
import os, subprocess, sys, time
sys.path.insert(0, "dot_engine")
import engine as E

TAG, CAP, SECONDS = "clip-test-dot", 0.40, 7
PROMPT = (
 "Photorealistic cinematic footage, vertical framing, one single unbroken continuous shot with no cuts. Side view at bumper height on a straight empty desert road, "
 "two plain cars, a white one on the left and a grey one on the right. Between their bumpers floats one small glowing orange ball of light, about the size of an orange, "
 "with no face. It is the only orange object. Comic cartoon physics for the ball only, everything else realistic. "
 "Second 0 to 1: the ball is round, and the grey car rolls slowly closer. Second 1 to 2: the two bumpers squeeze the ball. "
 "Second 2 to 4: the ball is squashed completely flat and wide like a thin glowing orange pancake between the bumpers, wobbling. "
 "Second 4 to 5: the cars roll apart and the flat pancake suddenly puffs up like a balloon with one bouncy pop. "
 "Second 5 to 7: perfectly round again, it floats up calmly onto the roof of the white car and rests there, unbothered. "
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
subprocess.run(["gh", "release", "create", TAG, "clip.mp4", "--title", TAG, "--notes", f"Gag test only. Cost about ${cost:.2f}.", "--prerelease",
                "--target", os.environ["GITHUB_SHA"]], check=True)
