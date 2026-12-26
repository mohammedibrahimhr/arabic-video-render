# Word timings only: no provider call, no cost.
import json,subprocess,numpy as np
from faster_whisper import WhisperModel
O="full/fix1";m=WhisperModel("large-v3-turbo",device="cpu",compute_type="int8");r={}
for i in range(1):
    a=np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i",f"{O}/t{i}.wav","-f","s16le","-ac","1","-ar","16000","-"],capture_output=True,check=True).stdout,np.int16).astype(np.float32)/32768
    seg,_=m.transcribe(a,language="ar",word_timestamps=True)
    r[i]=[[round(x.start,2),round(x.end,2),x.word.strip(),round(x.probability,2)] for g in seg for x in g.words]
json.dump(r,open(O+"/words.json","w"),ensure_ascii=False,indent=0)
