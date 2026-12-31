import numpy as np,subprocess
from scipy.signal import butter,sosfilt,fftconvolve
SR=48000;V='/home/claude/vcsl/Chordophones/Zithers/Upright Piano, Knight/Sustains/';N=int(6.9*SR)
ld=lambda f,c:np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-f','f32le','-ac',str(c),'-ar',str(SR),'-'],capture_output=True).stdout,np.float32).reshape(-1,c)
lp=lambda x,f:sosfilt(butter(2,f,'low',fs=SR,output='sos'),x,axis=0)
def nt(f,semi):
    x=ld(V+f,2);on=np.argmax(np.abs(x).max(1)>.02*np.abs(x).max());x=x[max(0,on-120):on+6*SR];r=2**(semi/12);i=np.arange(int(len(x)/r))*r
    x=np.stack([np.interp(i,np.arange(len(x)),x[:,k]) for k in(0,1)],1);return x/np.abs(x).max()
bed=np.zeros((N+8*SR,2))
def put(x,t,g): i=int(t*SR);bed[i:i+len(x)]+=x*g
put(lp(nt('Player_vl1_rr1_D#2.wav',-1),900),.05,.22)                 # low D under the sentence
put(lp(nt('Player_vl1_rr1_D#4.wav',-1),3300),2.85,.62)               # the dot lands
put(lp(nt('Player_vl1_rr1_D#2.wav',-1),900),2.85,.25)
put(lp(nt('Player_vl1_rr1_A4.wav',0),3300),3.8,.30)                  # it touches the English name
rng=np.random.default_rng(1);t=np.arange(int(3.4*SR))/SR;ir=rng.normal(0,1,(len(t),2))*np.exp(-t*2.03)[:,None]
ir=sosfilt(butter(2,[180,4200],'band',fs=SR,output='sos'),ir,axis=0);ir/=np.sqrt((ir**2).sum(0))
wet=np.stack([fftconvolve(bed[:,k],ir[:,k])[:len(bed)] for k in(0,1)],1);bed=(bed*.75+wet*.42)[:N]
v=ld('/home/claude/arabic-video-render/story/outro/take2.wav',1)[:,0].copy();out=np.zeros(N)
act=[];
for a,b,at in((0,.98,.30),(1.44,2.16,1.62),(2.78,3.44,2.46),(4.27,4.90,4.15),(5.60,6.55,4.98)):   # phrases, long gaps tightened
    s=v[int(a*SR):int(b*SR)].copy();k=int(.03*SR);s[:k]*=np.linspace(0,1,k);s[-k:]*=np.linspace(1,0,k);act.append(s);i=int(at*SR);out[i:i+len(s)]+=s
z=np.concatenate(act);rms=np.sqrt((z[np.abs(z)>.02]**2).mean());out*=10**(-14.5/20)/rms
out=np.tanh(out*1.05)/1.05 if np.abs(out).max()>.85 else out
e=np.convolve(np.abs(out),np.ones(8000)/8000,'same');bed*=.30/np.abs(bed).max();duck=1-.35*np.clip(e/.06,0,1)
m=bed*duck[:,None]+out[:,None];f=int(.6*SR);m[-f:]*=np.linspace(1,0,f)[:,None];print('peak',np.abs(m).max())
m*=min(1,.84/np.abs(m).max());subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ac','2','-ar',str(SR),'-i','-','card2.wav'],input=m.astype(np.float32).tobytes(),check=True)
