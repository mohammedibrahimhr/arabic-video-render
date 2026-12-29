"""One-off voice audition for the story channel. The owner approved up to 0.15 USD for three voices; a rerun never pays again."""
import json, os, subprocess, sys, time, urllib.request
import numpy as np
CAP = 0.15; EP = "google/gemini-3.8-flash-tts"; TAG = "story-woolpit-voices"
TEXT = "\n".join(c[0] for c in json.load(open("story/cues.json", encoding="utf-8"))).replace("800", "تمنميت")
BASE = ("Native Cairene Egyptian Arabic, spoken everyday dialect, never formal Arabic. Pronounce every written jeem as the hard Egyptian g. "
        "Intimate storyteller telling a strange true mystery to young adults late at night: quiet and curious at first, tension rising, "
        "a real pause at every ellipsis, a hushed soft tone when the boy dies, wonder when the girl describes her land, "
        "and a direct personal challenge in the last three lines. Natural lively pace, not slow. Read the exact script with no added words.")
VOICES = {"Algenib": " A mature male with a deep, slightly gravelly voice.", "Enceladus": " A younger male, close to the microphone, suspenseful.",
          "Sulafat": " A warm female storyteller with quiet confidence."}
H = {"Authorization": "Key " + os.environ["FAL_API_KEY"].strip(), "Content-Type": "application/json"}
def get(u, b=None):
    with urllib.request.urlopen(urllib.request.Request(u, data=json.dumps(b).encode() if b else None, headers=H), timeout=120) as f: return json.loads(f.read())
if subprocess.run(["gh", "release", "view", TAG], capture_output=True).returncode == 0: sys.exit("already made; not paying twice")
p = [x for x in get("https://api.fal.ai/v1/models/pricing?endpoint_id=" + EP)["prices"] if x["endpoint_id"] == EP][0]
print("price", p, "chars", len(TEXT))
if p["currency"] != "USD" or not ((p["unit"] == "units" and p["unit_price"] == 1) or "character" in str(p["unit"]).lower()): sys.exit("unexpected price unit")
PER_1000 = .05   # fal page lists 0.045 USD per 1000 spoken characters; the style text is free
each = PER_1000 * len(TEXT) / 1000; total = each * len(VOICES)
print("total usd", round(total, 4))
if total > CAP: sys.exit("over the approved cap; nothing bought")
subprocess.run(["gh", "release", "create", TAG, "--title", TAG, "--notes", "Voice audition only.", "--prerelease", "--target", os.environ["GITHUB_SHA"]], check=True)  # marks the purchase before it happens
from faster_whisper import WhisperModel
M = WhisperModel("large-v3-turbo", device="cpu", compute_type="int8"); files = []; bill = {"usd": round(total, 4)}
for n, extra in VOICES.items():
    r = get("https://queue.fal.run/" + EP, {"prompt": TEXT, "style_instructions": BASE + extra, "voice": n}); end = time.time() + 600
    while get(r["status_url"]).get("status") != "COMPLETED":
        if time.time() > end: sys.exit("timeout " + n + " " + r["request_id"])
        time.sleep(4)
    urllib.request.urlretrieve(get(r["response_url"])["audio"]["url"], n + ".raw")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", n + ".raw", "-ar", "48000", "-ac", "1", n + ".wav"], check=True)
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", n + ".wav", "-f", "s16le", "-ac", "1", "-ar", "16000", "-"], capture_output=True, check=True).stdout
    seg, _ = M.transcribe(np.frombuffer(pcm, np.int16).astype(np.float32) / 32768, language="ar", word_timestamps=True, initial_prompt="حكاية بالعامية المصرية.")
    json.dump([[x.start, x.end, x.word.strip()] for g in seg for x in g.words], open(n + ".json", "w"), ensure_ascii=False)
    subprocess.run(["gh", "release", "upload", TAG, n + ".wav", n + ".json"], check=True)
json.dump(bill, open("bill.json", "w")); subprocess.run(["gh", "release", "upload", TAG, "bill.json"], check=True)
