import json,os,time,urllib.request,urllib.error,subprocess
H={"Authorization":"Key "+os.environ["FAL_API_KEY"].strip(),"Content-Type":"application/json"}
D=os.path.dirname(os.path.abspath(__file__));O=D+"/out";os.makedirs(O,exist_ok=True)
def call(u,b=None,h=H,t=180):
    with urllib.request.urlopen(urllib.request.Request(u,data=json.dumps(b).encode() if b else None,headers=h),timeout=t) as f:return f.read()
rep={}
for n,u in {"pricing":"https://api.fal.ai/v1/models/pricing?endpoint_id=meta/muse-video-2/text-to-video,heygen/heygen-video/text-to-video,google/gemini-3.8-flash-tts",
            "usage":"https://api.fal.ai/v1/models/usage?start=2026-12-26T00:00:00Z&expand=summary"}.items():
    try:rep[n]=json.loads(call(u))
    except urllib.error.HTTPError as e:rep[n]=f"{e.code} {e.read()[:300].decode(errors='replace')}"
    except Exception as e:rep[n]=repr(e)
text="كل حاجة حَوَاليك فيها نُقطة مِستَخبّية. تابِعنا... نِوَرّيهالَك."
style="Native Cairene Egyptian Arabic, natural colloquial pronunciation, warm confident male documentary narrator telling a gripping secret. Energetic pace, warm inviting closing line, short pause before the final word, confident friendly smile in the voice. Read the exact script with no added words."
for v in ("Iapetus",):
    try:
        s=json.loads(call("https://queue.fal.run/google/gemini-3.8-flash-tts",{"prompt":text,"style_instructions":style,"voice":v}))
        for _ in range(100):
            if json.loads(call(s["status_url"])).get("status")=="COMPLETED":break
            time.sleep(3)
        u=json.loads(call(s["response_url"]))["audio"]["url"];p=f"{O}/cta.wav"
        open(p,"wb").write(call(u,h={"User-Agent":"Mozilla/5.0"}))
        rep[v]="ok"
    except urllib.error.HTTPError as e:rep[v]=f"{e.code} {e.read()[:400].decode(errors='replace')}"
    except Exception as e:rep[v]=repr(e)
json.dump(rep,open(O+"/cta.json","w"),ensure_ascii=False,indent=0)
