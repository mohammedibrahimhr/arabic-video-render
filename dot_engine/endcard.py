"""Closing card at native 1080x1920: the dot settles behind the door of the logo, a spark of it lands on the i of Hidden, then drops onto the kha of the Arabic name."""
import os, cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets"); W, H = 1080, 1920; OR = np.array([255, 148, 26], np.float32); FRAMES = 134
F = lambda n, s: ImageFont.truetype(os.path.join(A, n), s, layout_engine=ImageFont.Layout.RAQM)
def ss(a, b, x): t = min(1, max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
def text(t, font, x, y, rtl, anchor="ms"):
    im = Image.new("L", (W, H)); ImageDraw.Draw(im).text((x, y), t, font=font, fill=255, anchor=anchor, **({"direction": "rtl", "language": "ar"} if rtl else {})); m = np.asarray(im); return (cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((1, 3), np.uint8)) if rtl else m).astype(np.float32) / 255   # closing hides the seams between joined Arabic letters
def small(m, lim): n, l, s, c = cv2.connectedComponentsWithStats((m > .4).astype(np.uint8)); return sorted([(c[i][0], c[i][1], l == i, s[i]) for i in range(1, n) if max(s[i][2], s[i][3]) < lim], key=lambda q: -q[0])
def build():
    fe = F("Poppins_600SemiBold.ttf", 118); t = "The H\u0131dden Dot"; x0 = (W - fe.getlength(t)) / 2; by = 885; en = text(t, fe, x0, by, False, "ls"); ix = x0 + fe.getlength("The H") + fe.getlength("\u0131") / 2; top = by + fe.getbbox("\u0131", anchor="ls")[1]; re = 14.5; d1 = (ix, top - 26)
    fa = F("Cairo_700Bold.ttf", 104); m = text("النقطة الخفية", fa, W / 2, 1070, True); k = small(m, 30)[5]; m = text("النقطة الخفية", fa, W / 2 + ix - k[0], 1070, True); k = small(m, 30)[5]
    x, y, w, h = k[3][:4]; m = m.copy(); m[y - 3:y + h + 3, x - 3:x + w + 3] = 0; d2 = (ix, k[1] - 11)
    z = 300; lx = W / 2 - .355 * z; ty = 372; S = 4; dm = Image.new("L", (W * S, 400 * S), 0); q = lambda a, b: ((lx + a * z / 100) * S, (b * z / 100) * S)
    ImageDraw.Draw(dm).polygon([q(0, 13), q(38, 0), q(38, 100), q(0, 87)], fill=255); door = np.zeros((H, W), np.float32); door[ty:ty + 400] = np.asarray(dm.resize((W, 400), Image.LANCZOS), np.float32) / 255
    return dict(door=door, ld=(lx + .43 * z, ty + .5 * z), lr=.28 * z, en=en, ar=m, d1=d1, d2=d2, r=re, sl=text("كل حاجة حواليك فيها نقطة مستخبية", F("Cairo_400Regular.ttf", 56), W / 2, 1245, True), cta=text("تابعنا، نوريهالك", F("Cairo_600SemiBold.ttf", 60), W / 2, 1375, True))
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
def disc(o, p, r, a=1):
    d = np.hypot(xx - p[0], yy - p[1]); g = np.exp(-(d / (r * 2.6 + 8)) ** 2)[..., None] * .22 * a; o = o + OR * g; m = np.clip(r - d + .5, 0, 1)[..., None] * a; return o * (1 - m) + OR * m
def frame(C, i, p0, r0):
    """i: frames since the picture went black. p0, r0: where the dot is then."""
    o = np.zeros((H, W, 3), np.float32); L = lambda m, a, c: o * (1 - m[..., None] * a) + np.array(c, np.float32) * m[..., None] * a; WHITE = (246, 246, 246)
    t = ss(0, 12, i); o = disc(o, (p0[0] + (C["ld"][0] - p0[0]) * t, p0[1] + (C["ld"][1] - p0[1]) * t), r0 * (1 - t) + C["lr"] * t); a = ss(9, 19, i)
    if a: s = -60 * (1 - a); o = L(cv2.warpAffine(C["door"], np.float32([[1, 0, s], [0, 1, 0]]), (W, H)) if s < -.3 else C["door"], a, WHITE)
    o = L(C["en"], ss(15, 25, i), WHITE); o = L(C["ar"], ss(37, 47, i), WHITE); o = L(C["sl"], ss(42, 54, i), (176, 176, 176)); o = L(C["cta"], ss(80, 92, i), WHITE)
    if i > 19:                                             # a spark leaves the logo and lands on the i
        q = ss(19, 29, i); o = disc(o, (C["ld"][0] + (C["d1"][0] - C["ld"][0]) * q, C["ld"][1] + C["lr"] + (C["d1"][1] - C["ld"][1] - C["lr"]) * q ** 1.6), C["r"], min(1, (i - 19) / 3))
    if i > 29: q = min(1, (i - 29) / 9) ** 2; b = 0 if i < 38 else -9 * np.exp(-(i - 38) / 3) * abs(np.sin((i - 38) * .8)); o = disc(o, (C["d2"][0], C["d1"][1] + (C["d2"][1] - C["d1"][1]) * q + b), C["r"] * .92)
    return o.clip(0, 255).astype(np.uint8)
