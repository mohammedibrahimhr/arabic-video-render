import json,os,subprocess,numpy as np
from faster_whisper import WhisperModel
O="full/out";m=WhisperModel("large-v3-turbo",device="cpu",compute_type="int8");r={}
for v in("Charon","Iapetus"):
    seg,_=m.transcribe(np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i",f"{O}/{v}.wav","-f","s16le","-ac","1","-ar","16000","-"],capture_output=True,check=True).stdout,np.int16).astype(np.float32)/32768,language="ar",word_timestamps=True,initial_prompt="كلام بالعامية المصرية عن حفر نفق تحت البحر.")
    r[v]=[[round(x.start,2),round(x.end,2),x.word.strip(),round(x.probability,2)] for g in seg for x in g.words]
json.dump(r,open(O+"/align.json","w"),ensure_ascii=False)
