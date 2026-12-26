"""Closing card at native 1080x1920: the dot lands on the i of Hidden, then drops straight down onto the kha of the Arabic name."""
import os, cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets"); W, H = 1080, 1920; OR = np.array([255, 148, 26], np.float32); FRAMES = 134
F = lambda n, s: ImageFont.truetype(os.path.join(A, n), s, layout_engine=ImageFont.Layout.RAQM)
def ss(a, b, x): t = min(1, max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
def text(t, font, x, y, rtl, anchor="ms"):
    im = Image.new("L", (W, H)); ImageDraw.Draw(im).text((x, y), t, font=font, fill=255, anchor=anchor, **({"direction": "rtl", "language": "ar"} if rtl else {})); m = np.asarray(im); return (cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((1, 3), np.uint8)) if rtl else m).astype(np.float32) / 255   # closing hides the seams between joined Arabic letters
def small(m, lim): n, l, s, c = cv2.connectedComponentsWithStats((m > .4).astype(np.uint8)); return sorted([(c[i][0], c[i][1], l == i, s[i]) for i in range(1, n) if max(s[i][2], s[i][3]) < lim], key=lambda q: -q[0])
def build():
    fe = F("Poppins_600SemiBold.ttf", 118); t = "The H\u0131dden Dot"; x0 = (W - fe.getlength(t)) / 2; by = 800; en = text(t, fe, x0, by, False, "ls"); ix = x0 + fe.getlength("The H") + fe.getlength("\u0131") / 2; top = by + fe.getbbox("\u0131", anchor="ls")[1]; re = 14.5; d1 = (ix, top - 26)
    fa = F("Cairo_700Bold.ttf", 104); m = text("النقطة الخفية", fa, W / 2, 985, True); k = small(m, 30)[5]; m = text("النقطة الخفية", fa, W / 2 + ix - k[0], 985, True); k = small(m, 30)[5]
    x, y, w, h = k[3][:4]; m = m.copy(); m[y - 3:y + h + 3, x - 3:x + w + 3] = 0; d2 = (ix, k[1] - 11)
    return dict(en=en, ar=m, d1=d1, d2=d2, r=re, sl=text("كل حاجة حواليك فيها نقطة مستخبية", F("Cairo_400Regular.ttf", 56), W / 2, 1160, True), cta=text("تابعنا، نوريهالك", F("Cairo_600SemiBold.ttf", 60), W / 2, 1290, True))
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
def disc(o, p, r, a=1):
    d = np.hypot(xx - p[0], yy - p[1]); g = np.exp(-(d / (r * 2.6 + 8)) ** 2)[..., None] * .22 * a; o = o + OR * g; m = np.clip(r - d + .5, 0, 1)[..., None] * a; return o * (1 - m) + OR * m
def frame(C, i, p0, r0):
    """i: frames since the picture went black. p0, r0: where the dot is then."""
    o = np.zeros((H, W, 3), np.float32); L = lambda m, a, c: o * (1 - m[..., None] * a) + np.array(c, np.float32) * m[..., None] * a
    o = L(C["en"], ss(10, 20, i), (246, 246, 246)); o = L(C["ar"], ss(27, 39, i), (246, 246, 246)); o = L(C["sl"], ss(34, 48, i), (176, 176, 176)); o = L(C["cta"], ss(80, 92, i), (246, 246, 246)); t = ss(0, 12, i)
    if i > 18: q = min(1, (i - 18) / 11); q = q * q; b = 0 if i < 29 else -9 * np.exp(-(i - 29) / 3) * abs(np.sin((i - 29) * .8)); o = disc(o, (C["d2"][0], C["d1"][1] + (C["d2"][1] - C["d1"][1]) * q + b), C["r"] * .92)
    return disc(o, (p0[0] + (C["d1"][0] - p0[0]) * t, p0[1] + (C["d1"][1] - p0[1]) * t), r0 * (1 - t) + C["r"] * t).clip(0, 255).astype(np.uint8)
