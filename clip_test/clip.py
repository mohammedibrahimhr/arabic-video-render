"""One-off test of the squash gag (video 3, scene 6). One paid clip; a rerun never pays again."""
import os, subprocess, sys, time
sys.path.insert(0, "dot_engine")
import engine as E

TAG, CAP, SECONDS = "clip-test-dot-face", 0.40, 7
PROMPT = (
 "Cinematic footage, vertical framing, one single unbroken continuous shot with no cuts, close side view at bumper height on a straight empty desert road, "
 "two plain realistic cars, a white one on the left and a grey one on the right. Between their bumpers floats one small glowing orange ball character with two big expressive cartoon eyes "
 "and one small cartoon mouth, no arms, no legs, no nose, no hair. The face stays on the side turned to the camera the whole time. It is the only orange object. "
 "Exaggerated comic cartoon acting for the ball only, everything else realistic. "
 "Second 0 to 1: the ball looks relaxed, then notices the grey car rushing closer and its eyes go wide. "
 "Second 1 to 3: the two bumpers squash it completely flat like a pancake, eyes popping out huge, mouth wide open yelling. "
 "Second 3 to 4: the cars roll apart and it springs back round with one bouncy pop. "
 "Second 4 to 7: it lands and sits on the roof of the white car, half closes its eyes, gives the camera a calm unimpressed deadpan look and one slow blink. "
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
