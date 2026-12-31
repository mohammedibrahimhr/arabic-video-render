"""Six broadcast tones of the story channel's closing line, same narrator (Enceladus). Cap: 0.04 USD. A rerun never pays again."""
import json, os, subprocess, sys, time, urllib.request
import numpy as np
CAP = 0.04; EP = "google/gemini-3.8-flash-tts"; OUT = "story/outro_tones"
TEXT = "ده اللي نعرفه، والباقي لغز.\nتابعنا، ودوّر معانا."
BASE = ("Native Cairene Egyptian Arabic, natural colloquial pronunciation, never formal Arabic. Professional broadcast delivery: full chest voice, "
        "clear projection, crisp diction, no whispering, no breathiness. One connected flowing read with only short pauses. "
        "Read the exact script with no added words. ")
TAKES = [
 "The signature voice of a major TV network closing a prime-time show: strong, polished, confident, big. Lands hard on the last word of the first sentence, then a proud commanding invitation.",
 "A golden-age radio station announcer: deep, rich, resonant, rounded, elegant rhythm, authoritative and warm, as if saying the station's famous signature line.",
 "Warm confident male documentary narrator who has just told a gripping secret. Energetic pace, strong punchy opening, calm satisfying last line.",
 "A senior news anchor on a leading satellite channel signing off: steady, weighty, trustworthy, measured, falling final intonation, complete authority.",
 "The voice of a blockbuster cinema trailer: powerful, dramatic, low and intense with strong emphasis on every key word, then a bold direct call to the audience.",
 "A charismatic star TV presenter speaking to millions: bright, energetic, smiling confidence, lively melody in the voice, an irresistible invitation at the end.",
]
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
