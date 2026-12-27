"""One-off test of the squash gag (video 3, scene 6). One paid clip; a rerun never pays again."""
import os, subprocess, sys, time
sys.path.insert(0, "dot_engine")
import engine as E

TAG, CAP, SECONDS = "gag-cars-queue", 0.40, 7
PROMPT = (
 "Cinematic footage, vertical framing, one single unbroken continuous shot with no cuts, pure side view at bumper height on a straight empty desert highway. "
 "Two plain realistic cars drive one behind the other in the same lane and in the same direction, both facing and moving toward the LEFT of the frame. "
 "The car on the left is white and is in front: we see its REAR end with red tail lights and boot. The car on the right is grey and is behind: we see its FRONT with headlights and grille. "
 "They are never face to face. In the gap between the white car's rear bumper and the grey car's front bumper floats one small round glowing orange ball character with a soft warm inner light, "
 "two big expressive cartoon eyes and one small cartoon mouth, no arms, no legs, no nose, no hair, face turned to the camera. It is the only orange object. "
 "Comic cartoon acting for the ball only, everything else realistic. "
 "Second 0 to 1: the white car in front brakes suddenly, the grey car behind closes in, the ball looks and its eyes go wide. "
 "Second 1 to 3: the white car's rear and the grey car's front squash the ball completely flat like a pancake, eyes popping huge, mouth wide open yelling. "
 "Second 3 to 4: it springs out round with one bouncy pop. "
 "Second 4 to 7: it sits on the roof of the white car, half closes its eyes and gives the camera a calm deadpan look. "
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
