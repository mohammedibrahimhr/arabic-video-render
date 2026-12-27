"""Cars gag: top view of traffic slowing, then zoom to the two cars. One paid clip; a rerun never pays again."""
import os, subprocess, sys, time
sys.path.insert(0, "dot_engine")
import engine as E

TAG, CAP, SECONDS = "gag-cars-zoom", 0.40, 8
PROMPT = (
 "Cinematic footage, vertical framing, one single unbroken continuous camera move with no cuts, a straight desert highway. "
 "Second 0 to 2: high aerial view looking down on the road, one long line of many plain cars driving one behind the other in the same lane and direction, "
 "they slow down one after another, red brake lights coming on, the gaps closing. "
 "Second 2 to 3: the camera dives and zooms smoothly down to a close side view of just two of those cars at bumper height, a white car in front showing its REAR with tail lights, "
 "and a grey car behind it showing its FRONT, both facing the same direction, never face to face. In the gap floats one small round glowing orange ball character with a soft warm inner light, "
 "two big expressive cartoon eyes and one small cartoon mouth, no arms, no legs, no nose, no hair, face to the camera. It is the only orange object. "
 "Second 3 to 5: the gap closes and squashes the ball completely flat like a pancake, eyes popping huge, mouth wide open yelling. "
 "Second 5 to 6: it springs out round with one bouncy pop. "
 "Second 6 to 8: it sits on the roof of the white car, half closes its eyes and gives the camera a calm deadpan look. "
 "Comic cartoon acting for the ball only, everything else realistic. Plain unbranded cars with blank grilles, no badges, no logos, no text, no people, no crash, no damage, no speech, no music.")

if subprocess.run(["gh", "release", "view", TAG], capture_output=True).returncode == 0:
    sys.exit("already made; not paying twice")
fal = E.Fal(os.environ["FAL_API_KEY"].strip())
price, unit = fal.price(E.MUSE)
if unit != "seconds" or price * SECONDS > CAP:
    sys.exit(f"price {price}/{unit} is above the approved cap; nothing bought")
print("cost_usd", round(price * SECONDS, 4))
r = fal.submit(E.MUSE, {"prompt": PROMPT, "duration": SECONDS, "resolution": "720p", "aspect_ratio": "9:16"})
end = time.time() + 1500
while fal.status(r) != "COMPLETED":
    if time.time() > end: sys.exit("timeout " + r["request_id"])
    time.sleep(5)
fal.download(fal.result(r)["video"]["url"], "clip.mp4")
subprocess.run(["gh", "release", "create", TAG, "clip.mp4", "--title", TAG, "--notes", "Gag test only.", "--prerelease",
                "--target", os.environ["GITHUB_SHA"]], check=True)
