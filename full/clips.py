"""Paid clips. usage: clips.py CAP_USD NAME[:suffix]... each submitted once. Aborts if the live price is above $0.04/s."""
import json,os,sys,time,urllib.request,urllib.error
H={"Authorization":"Key "+os.environ["FAL_API_KEY"].strip(),"Content-Type":"application/json"}
D=os.path.dirname(os.path.abspath(__file__));O=D+"/out";EP="meta/muse-video-2/text-to-video"
def call(u,b=None,h=H,t=180):
    with urllib.request.urlopen(urllib.request.Request(u,data=json.dumps(b).encode() if b else None,headers=h),timeout=t) as f:return f.read()
price=json.loads(call("https://api.fal.ai/v1/models/pricing?endpoint_id="+EP))["prices"][0]["unit_price"]
S=json.load(open(D+"/shots.json"));cap=float(sys.argv[1]);names=sys.argv[2:]
cost=sum(S["shots"][n.split(":")[0]]["sec"] for n in names)*price;print("price",price,"cost",cost);assert price<=.0401 and cost<=cap
jobs=[]
for n in names:
    s=S["shots"][n.split(":")[0]]
    try:jobs.append((n.replace(":","_"),json.loads(call("https://queue.fal.run/"+EP,{"prompt":f"{S['style']} {s['prompt']} {S['end']}","duration":s["sec"],"resolution":"720p","aspect_ratio":"9:16"}))))
    except urllib.error.HTTPError as e:print(n,e.code,e.read()[:300])
end=time.time()+1500
while jobs and time.time()<end:
    for j in jobs[:]:
        try:
            if json.loads(call(j[1]["status_url"])).get("status")!="COMPLETED":continue
            jobs.remove(j);u=json.loads(call(j[1]["response_url"]))["video"]["url"]
            open(f"{O}/{j[0]}.mp4","wb").write(call(u,h={"User-Agent":"Mozilla/5.0"},t=300));print(j[0],"ok")
        except urllib.error.HTTPError as e:print(j[0],e.code,e.read()[:300])
        except Exception as e:print(j[0],repr(e))
    time.sleep(6)
