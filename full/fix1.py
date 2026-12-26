# Re-records only the opening line. Four short takes, about $0.06 in total.
import json,os,time,urllib.request,subprocess
H={"Authorization":"Key "+os.environ["FAL_API_KEY"].strip(),"Content-Type":"application/json"};O="full/fix1";os.makedirs(O,exist_ok=True)
def call(u,b=None,h=H,t=180):
    with urllib.request.urlopen(urllib.request.Request(u,data=json.dumps(b).encode() if b else None,headers=h),timeout=t) as f:return f.read()
text="لو عَمَلت فَتحة في قاع البحر، البحر كلّه هينزل عليك! طب إزّاي بيِحفُروا تحته نَفَق للقطر؟"
style="Native Cairene Egyptian Arabic, natural colloquial pronunciation, warm confident male documentary narrator telling a gripping secret. Energetic pace, strong punchy opening line, short suspense pause before the surprise, calm satisfying last line. Read the exact script with no added words."
assert len(text)<200
from faster_whisper import WhisperModel
m=WhisperModel("large-v3-turbo",device="cpu",compute_type="int8");rep={}
for i in range(4):
    try:
        s=json.loads(call("https://queue.fal.run/google/gemini-3.8-flash-tts",{"prompt":text,"style_instructions":style,"voice":"Iapetus"}))
        for _ in range(80):
            if json.loads(call(s["status_url"])).get("status")=="COMPLETED":break
            time.sleep(3)
        p=f"{O}/t{i}.wav";open(p,"wb").write(call(json.loads(call(s["response_url"]))["audio"]["url"],h={"User-Agent":"Mozilla/5.0"}))
        seg,_=m.transcribe(p,language="ar",word_timestamps=True,initial_prompt="كلام بالعامية المصرية عن حفر نفق تحت البحر.")
        rep[i]=[[round(x.start,2),round(x.end,2),x.word.strip(),round(x.probability,2)] for g in seg for x in g.words]
    except Exception as e:rep[i]=repr(e)[:300]
json.dump(rep,open(O+"/words.json","w"),ensure_ascii=False,indent=0)
