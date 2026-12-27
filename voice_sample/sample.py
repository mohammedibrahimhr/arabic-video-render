"""One-off audition of two voices for the dot. Paid once per voice; a rerun never pays again."""
import json, os, subprocess, sys, time, urllib.request

TEXT = "الحقوني! أنا اتزنقت بين العربيتين! ... استنوا... أنا كويسة، محدش يقلق."
STYLE = ("Native Cairene Egyptian Arabic. A cheerful, light, playful female cartoon character, soft but clear, "
         "comic timing: funny panic in the first part, relieved and cheeky at the end. Read the exact script with no added words.")
TAG = "voice-sample-dot"
H = {"Authorization": "Key " + os.environ["FAL_API_KEY"].strip(), "Content-Type": "application/json"}

def get(url, body=None):
    data = json.dumps(body).encode() if body else None
    with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=H), timeout=120) as f:
        return json.loads(f.read())

if subprocess.run(["gh", "release", "view", TAG], capture_output=True).returncode == 0:
    sys.exit("samples already made; not paying twice")
files = []
for name in ("Leda", "Achernar"):
    r = get("https://queue.fal.run/google/gemini-3.8-flash-tts", {"prompt": TEXT, "style_instructions": STYLE, "voice": name})
    end = time.time() + 600
    while get(r["status_url"]).get("status") != "COMPLETED":
        if time.time() > end: sys.exit("timeout for " + name)
        time.sleep(5)
    urllib.request.urlretrieve(get(r["response_url"])["audio"]["url"], name + ".raw")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", name + ".raw", "-b:a", "128k", name + ".mp3"], check=True)
    files.append(name + ".mp3")
subprocess.run(["gh", "release", "create", TAG, *files, "--title", TAG, "--notes", "Voice audition only.", "--prerelease",
                "--target", os.environ["GITHUB_SHA"]], check=True)
