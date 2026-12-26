import json,os
from faster_whisper import WhisperModel
O="full/out";m=WhisperModel("large-v3-turbo",device="cpu",compute_type="int8");r={}
for v in("Charon","Iapetus"):
    seg,_=m.transcribe(f"{O}/{v}.wav",language="ar",word_timestamps=True,initial_prompt="كلام بالعامية المصرية عن حفر نفق تحت البحر.")
    r[v]=[[round(x.start,2),round(x.end,2),x.word.strip(),round(x.probability,2)] for g in seg for x in g.words]
json.dump(r,open(O+"/align.json","w"),ensure_ascii=False)
