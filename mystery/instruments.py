"""Locked: the piano, pads, glass, drums, bells and effects of the channel (VCSL recordings, CC0)."""
import numpy as np,glob,re,json,subprocess
from scipy.signal import butter,sosfilt,fftconvolve
SR=48000;TL=json.load(open('time.json'));D=TL['dur'];N=int((D+.05)*SR);at={s['n']:s['at'] for s in TL['sc']};en={s['n']:s['end'] for s in TL['sc']}
import os;V=os.environ['VCSL'].rstrip('/')+'/'
def load(f): return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-f','f32le','-ac','2','-ar',str(SR),'-'],capture_output=True).stdout,np.float32).reshape(-1,2).copy()
def lp(x,f,o=2): return sosfilt(butter(o,f,'low',fs=SR,output='sos'),x,axis=0)
def hp(x,f,o=2): return sosfilt(butter(o,f,'high',fs=SR,output='sos'),x,axis=0)
def bp(x,a,b): return sosfilt(butter(2,[a,b],'band',fs=SR,output='sos'),x,axis=0)
PC=dict(zip(['C','C#','D','D#','E','F','F#','G','G#','A','A#','B'],range(12)));P={}
for f in glob.glob(V+'Chordophones/Zithers/Upright Piano, Knight/Sustains/*vl1*'):
    m=re.search(r'_([A-G]#?)(-?\d)\.wav',f);P[12*(int(m[2])+2)+PC[m[1]]]=f
C={}
def shift(x,r):
    n=int(len(x)/r);i=np.arange(n)*r;return np.stack([np.interp(i,np.arange(len(x)),x[:,k]) for k in(0,1)],1)
def note(m):
    if m not in C:
        k=min(P,key=lambda q:abs(q-m));x=load(P[k]);on=np.argmax(np.abs(x).max(1)>.02*np.abs(x).max());x=x[max(0,on-120):on+9*SR]
        x=shift(x,2**((m-k)/12));x=x/np.sqrt((x[2000:30000]**2).mean())*.05;C[m]=lp(x,min(5200,900+m*38))
    return C[m]
mus=np.zeros((N+6*SR,2));sfx=np.zeros((N+6*SR,2));rng=np.random.default_rng(4)
def put(b,x,t,g=1,pan=0):
    i=int(max(0,t)*SR);x=x[:len(b)-i];b[i:i+len(x)]+=x*g*np.array([min(1,1-pan),min(1,1+pan)])
def play(m,t,v,l=3.2,pan=None):
    x=note(m)[:int(l*SR)].copy();f=min(len(x),int(.5*SR));x[-f:]*=np.linspace(1,0,f)[:,None]**2;put(mus,x,t+rng.normal(0,.007),v*rng.uniform(.92,1.06),(m-64)/70 if pan is None else pan)
def tone(f,l): t=np.arange(int(l*SR))/SR;return t,2*np.pi*f*t
def pad(ms,t,l,g):
    out=0
    for m in ms:
        for d in(-.06,.05):
            tt,ph=tone(440*2**((m+d-69)/12),l);out=out+sum(np.sin(k*ph+k*m)/k**1.7 for k in range(1,7))
    e=np.minimum(1,np.minimum(tt/1.1,(l-tt)/1.2)).clip(0,1);x=lp(out*e,1300);put(mus,np.stack([x,np.roll(x,430)],1),t,g*.011)
def dens(t):
    for a,b in[('hook',1),('witness',1),('field',3),('pit',1),('reveal',2),('cold',0),('clothes',2),('reveal2',3),('house',2),('table',2),('beans',1),('beans2',3),('boy',0),('girl',3),('ask',1),('askclose',0),('land',2),('bells',2),('flash',3),('theory',3),('theory2',2),('you',2),('end',1)]:
        if at[a]<=t<en[a]: return b
    return 1
G={63:'glass1_D#4',66:'glass2_F#4',70:'glass3_A#4',74:'glass4_D5'}
def glass(m,t,l,g):
    k=min(G,key=lambda q:abs(q-m+12));f=glob.glob(V+f'Idiophones/Friction Idiophones/Wine Glasses/Sustains/Slow/{G[k]}*')[0];x=shift(load(f),2**((m-12-k)/12))[:int(l*SR)];x=x/(np.abs(x).max()+1e-6);e=np.ones(len(x));a=min(len(x)//2,SR);e[:a]=np.linspace(0,1,a);e[-a:]*=np.linspace(1,0,a);put(mus,x*e[:,None],t,g)
def noise(l): return rng.normal(0,.3,(int(l*SR),2))
def env(x,a,r): n=len(x);t=np.arange(n)/SR;return x*(np.minimum(1,t/a)*np.minimum(1,(n/SR-t)/r).clip(0,1))[:,None]
def whoosh(t,g=.3,l=.55,f=900): 
    x=noise(l);k=np.linspace(0,1,len(x));y=sum(bp(x,a,a*2.2)*np.exp(-((k-c)/.22)**2)[:,None] for a,c in((f*.4,.3),(f,.5),(f*2,.65)));put(sfx,y,t-l*.55,g)
def boom(t,g=.7): 
    f=load(V+'Membranophones/Struck Membranophones/Frame Drum/HDrumL_Hit_v3_rr1_Sum.wav');put(sfx,f/np.abs(f).max(),t,g*.5);tt=np.arange(int(1.2*SR))/SR;x=np.sin(2*np.pi*(46*tt+18*(1-np.exp(-tt*14))/14*3))*np.exp(-tt*3.6);put(sfx,np.stack([x,x],1),t,g*.6)
wc=lambda n:load(V+f'Idiophones/Struck Idiophones/Mark Trees/Legacy/windchimes_{n}.wav')
def chime(n,t,g): x=wc(n);put(sfx,x/np.abs(x).max(),t,g)
hm=[V+f'Membranophones/Struck Membranophones/Frame Drum/HDrumS_HitMuted_v2_rr{i}_Sum.wav' for i in(1,2)]
def tap(t,g=.2,i=0): x=load(hm[i%2]);put(sfx,x/np.abs(x).max(),t,g)
