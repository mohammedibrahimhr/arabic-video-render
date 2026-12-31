"""Closing line of the story channel, in the narrator's voice (Enceladus). Owner's cap: 0.05 USD. A rerun never pays again."""
import json, os, subprocess, sys, time, urllib.request
import numpy as np
CAP = 0.05; EP = "google/gemini-3.8-flash-tts"; OUT = "story/outro"
TEXT = "ده اللي نعرفه... والباقي لغز.\nتابعنا، ودوّر معانا."
BASE = ("Native Cairene Egyptian Arabic, spoken everyday dialect, never formal Arabic. Pronounce every written jeem as the hard Egyptian g. "
        "Intimate storyteller closing a strange true mystery for young adults late at night. A younger male, close to the microphone, suspenseful. "
        "Say the first words quietly and surely, take a real pause at the ellipsis, then say the channel name slowly with weight and wonder. "
        "Pause, then a warm short invitation. Read the exact script with no added words.")
TAKES = ["", " Slightly hushed.", " Natural lively pace, not slow."]
if os.path.exists(OUT): sys.exit("already made; not paying twice")
H = {"Authorization": "Key " + os.environ["FAL_API_KEY"].strip(), "Content-Type": "application/json"}
def get(u, b=None):
    with urllib.request.urlopen(urllib.request.Request(u, data=json.dumps(b).encode() if b else None, headers=H), timeout=120) as f: return json.loads(f.read())
p = [x for x in get("https://api.fal.ai/v1/models/pricing?endpoint_id=" + EP)["prices"] if x["endpoint_id"] == EP][0]
print("price", p, "chars", len(TEXT))
if p["currency"] != "USD" or not ((p["unit"] == "units" and p["unit_price"] == 1) or "character" in str(p["unit"]).lower()): sys.exit("unexpected price unit")
total = .05 * len(TEXT) / 1000 * len(TAKES); print("total usd", round(total, 4))
if total > CAP: sys.exit("over the approved cap; nothing bought")
os.makedirs(OUT); bill = {"usd": round(total, 4), "takes": len(TAKES), "text": TEXT}
for i, extra in enumerate(TAKES, 1):
    r = get("https://queue.fal.run/" + EP, {"prompt": TEXT, "style_instructions": BASE + extra, "voice": "Enceladus"}); end = time.time() + 300
    while get(r["status_url"]).get("status") != "COMPLETED":
        if time.time() > end: sys.exit("timeout " + r["request_id"])
        time.sleep(3)
    urllib.request.urlretrieve(get(r["response_url"])["audio"]["url"], "t.raw")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "t.raw", "-ar", "48000", "-ac", "1", f"{OUT}/take{i}.wav"], check=True)
json.dump(bill, open(OUT + "/bill.json", "w"), ensure_ascii=False)
try:
    from faster_whisper import WhisperModel
    M = WhisperModel("large-v3-turbo", device="cpu", compute_type="int8")
    for i in range(1, len(TAKES) + 1):
        pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", f"{OUT}/take{i}.wav", "-f", "s16le", "-ac", "1", "-ar", "16000", "-"], capture_output=True, check=True).stdout
        seg, _ = M.transcribe(np.frombuffer(pcm, np.int16).astype(np.float32) / 32768, language="ar", word_timestamps=True, initial_prompt="حكاية بالعامية المصرية.")
        json.dump([[x.start, x.end, x.word.strip()] for g in seg for x in g.words], open(f"{OUT}/take{i}.json", "w"), ensure_ascii=False)
except Exception as e: print("transcript failed", e)
