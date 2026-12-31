"""Cover in the approved style: black and white picture, one orange dot, two white lines.
python kit/cover.py <picture or clip.mp4> "first line" "second line" out.jpg [--at seconds] [--dot x,y,radius on 1080x1920, placed exactly over the dot already in the clip] [--sizes 330,300]"""
import argparse, os, subprocess, tempfile
import cv2, numpy as np
A = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dot_engine", "assets")
a = argparse.ArgumentParser(); [a.add_argument(x) for x in ("src", "one", "two", "out")]; a.add_argument("--at", type=float); a.add_argument("--dot"); a.add_argument("--sizes", default="330,300"); a = a.parse_args()
if a.at is None: f = cv2.imread(a.src)
else: v = cv2.VideoCapture(a.src); v.set(cv2.CAP_PROP_POS_MSEC, a.at * 1000); f = v.read()[1]
h, w = f.shape[:2]; k = max(1080 / w, 1920 / h); f = cv2.resize(f, (round(w * k), round(h * k)), interpolation=cv2.INTER_LANCZOS4); y, x = (f.shape[0] - 1920) // 2, (f.shape[1] - 1080) // 2; f = f[y:y + 1920, x:x + 1080]
if a.dot:                                                       # a finished black and white base with its dot needs no --dot
    X, Y, R = map(int, a.dot.split(",")); g = cv2.cvtColor(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR).astype("f4") * .92; d = np.hypot(*(np.indices((1920, 1080)) - np.array([Y, X])[:, None, None])).astype("f4")
    glow = np.clip(1 - (d - R) / (1.6 * R), 0, 1)[..., None] ** 2 * .55; g = g * (1 - glow * .5) + np.array([26, 148, 255], "f4") * glow * .7; ball = np.clip(R - d + .5, 0, 1)[..., None]; core = np.array([26, 148, 255], "f4") + np.array([34, 36, 0], "f4") * np.clip(1 - d / R, 0, 1)[..., None]; f = np.clip(g * (1 - ball) + core * ball, 0, 255).astype("u1")
s1, s2 = a.sizes.split(","); r = "\u200f"
ass = f"""[Script Info]
PlayResX: 1080
PlayResY: 1920
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: A,Cairo ExtraBold,215,&H00FFFFFF,&H00000000,&H80000000,0,1,9,3,5,20,20,20,1
[Events]
Format: Layer, Start, End, Style, Text
Dialogue: 0,0:00:00.00,0:00:09.00,A,{{\\fs{s1}\\pos(540,1330)}}{r}{a.one}{r}
Dialogue: 0,0:00:00.00,0:00:09.00,A,{{\\fs{s2}\\pos(540,1545)}}{r}{a.two}{r}
"""
with tempfile.TemporaryDirectory() as t:
    cv2.imwrite(t + "/b.png", f); open(t + "/t.ass", "w").write(ass); out = os.path.abspath(a.out)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "b.png", "-i", os.path.join(A, "watermark.png"), "-filter_complex", f"[0][1]overlay=(W-w)/2:H*0.162[x];[x]ass=t.ass:fontsdir={A}", "-frames:v", "1", "-update", "1", "-q:v", "3", out], cwd=t, check=True)
print(a.out)
