import numpy as np,glob,re,json,subprocess
from scipy.signal import butter,sosfilt,fftconvolve
SR=48000;TL=json.load(open('time.json'));D=TL['dur'];N=int((D+.05)*SR);at={s['n']:s['at'] for s in TL['sc']};en={s['n']:s['end'] for s in TL['sc']}
V='/home/claude/vcsl/'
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
E8=.375;BAR=8*E8
ch={'Dm':[38,50,57,62,65],'Bb':[34,46,53,58,62],'F':[41,53,57,60,65],'C':[36,48,55,60,64],'Gm':[43,50,55,58,62],'A':[33,45,52,57,61],'D':[38,50,57,62,66],'Am':[33,45,52,57,60]}
prog=['Dm','Bb','Gm','F','C','Dm','Bb','A','Dm','Bb','Gm','Dm','F','C','Bb','Gm','A','Bb','C','Dm','Bb','A','Dm','Dm']
# arpeggio density per bar: 0 silence, 1 sparse, 2 half notes moving, 3 full
def dens(t):
    for a,b in[('hook',1),('witness',1),('field',3),('pit',1),('reveal',2),('cold',0),('clothes',2),('reveal2',3),('house',2),('table',2),('beans',1),('beans2',3),('boy',0),('girl',3),('ask',1),('askclose',0),('land',2),('bells',2),('flash',3),('theory',3),('theory2',2),('you',2),('end',1)]:
        if at[a]<=t<en[a]: return b
    return 1
pat=[1,2,3,4,3,2,3,2]
for b,c in enumerate(prog):
    t0=b*BAR+.02;n=ch[c]
    if t0>D-1.2: break
    pad(n[1:],t0-.4,BAR+1.3,1.0 if dens(t0+.5)!=1 else .75);play(n[0],t0,.62,3.4)
    for i in range(8):
        t=t0+i*E8;q=dens(t)
        if q==3 or q==2 and i%2==0 or q==1 and i in(0,4): play(n[pat[i]]+(12 if q>=2 and i in(3,) else 0),t,[.5,.38,.44,.5][min(i%4,3)]*(.8 if q==3 else .9),2.4)
# melody (written for this film), beats in eighths
mel=[(0,[(0,69),(3,65),(4,64),(6,62)]),(1,[(0,65),(5,62)]),(3,[(0,69),(2,72),(5,70),(6,69)]),(4,[(0,67),(4,64)]),(7,[(0,64),(4,61)]),(8,[(0,69),(3,65),(4,64),(6,62)]),(9,[(0,65),(4,70)]),(12,[(0,72),(2,69),(4,77),(6,76)]),(15,[(0,74),(3,70),(4,69),(6,67)]),(16,[(0,69),(4,73)]),(17,[(0,74),(4,77)]),(18,[(0,76),(4,72)]),(21,[(0,69),(3,65),(4,64),(6,61)]),(22,[(0,62),(4,69)])]
for b,ns in mel:
    for e,m in ns:
        t=b*BAR+e*E8
        if t<D-1.6: play(m,t,.92,3.6)
        if t<D-1.6 and at['land']<=t<en['flash']: play(m+12,t+.02,.4,3.2)
G={63:'glass1_D#4',66:'glass2_F#4',70:'glass3_A#4',74:'glass4_D5'}
def glass(m,t,l,g):
    k=min(G,key=lambda q:abs(q-m+12));f=glob.glob(V+f'Idiophones/Friction Idiophones/Wine Glasses/Sustains/Slow/{G[k]}*')[0];x=shift(load(f),2**((m-12-k)/12))[:int(l*SR)];x=x/(np.abs(x).max()+1e-6);e=np.ones(len(x));a=min(len(x)//2,SR);e[:a]=np.linspace(0,1,a);e[-a:]*=np.linspace(1,0,a);put(mus,x*e[:,None],t,g)
for m,t,l in[(74,.2,6),(77,9,5),(74,at['reveal']+1.4,4),(81,at['boy'],3),(77,at['land'],5),(81,at['land']+1.5,6),(74,at['bells'],3.4),(74,at['end']-1,4)]: glass(m,t,l,.045)
# ---- effects
def noise(l): return rng.normal(0,.3,(int(l*SR),2))
def env(x,a,r): n=len(x);t=np.arange(n)/SR;return x*(np.minimum(1,t/a)*np.minimum(1,(n/SR-t)/r).clip(0,1))[:,None]
def whoosh(t,g=.3,l=.55,f=900): 
    x=noise(l);k=np.linspace(0,1,len(x));y=sum(bp(x,a,a*2.2)*np.exp(-((k-c)/.22)**2)[:,None] for a,c in((f*.4,.3),(f,.5),(f*2,.65)));put(sfx,y,t-l*.55,g)
def boom(t,g=.7): 
    f=load(V+'Membranophones/Struck Membranophones/Frame Drum/HDrumL_Hit_v3_rr1_Sum.wav');put(sfx,f/np.abs(f).max(),t,g*.5);tt=np.arange(int(1.2*SR))/SR;x=np.sin(2*np.pi*(46*tt+18*(1-np.exp(-tt*14))/14*3))*np.exp(-tt*3.6);put(sfx,np.stack([x,x],1),t,g*.6)
for s in TL['sc']:
    if s.get('wipe'): whoosh(s['at'],.32)
for i in range(16): 
    t=1.8+i*.17
    if t<at['hook']+.52*(en['hook']-at['hook']): put(sfx,env(bp(noise(.11),2600,7000),.02,.06),t,.05*rng.uniform(.6,1.2),.2)
put(sfx,env(lp(hp(noise(at['house']-at['field']),160),720),.8,.9),at['field'],.16)
put(sfx,env(lp(hp(noise(D-at['you']),160),620),.8,.9),at['you'],.14);put(sfx,env(lp(hp(noise(en['flash']-at['flash']),160),720),.2,.6),at['flash'],.14)
for i in range(4): put(sfx,env(bp(noise(.22),1800,6000),.1,.1),at['field']+.35+i*.98,.14,(-1)**i*.4)
hit=at['reveal']+.42*(en['reveal']-at['reveal']);whoosh(hit,.35,.9,700);boom(hit,.85)
wc=lambda n:load(V+f'Idiophones/Struck Idiophones/Mark Trees/Legacy/windchimes_{n}.wav')
def chime(n,t,g): x=wc(n);put(sfx,x/np.abs(x).max(),t,g)
boom(.44,.55);chime('fastAsc1',.40,.13);whoosh(.40,.2,.5,800);whoosh(1.72,.2,.35,1000)
chime('fastAsc1',hit-.05,.16);chime('slowDesc1',at['boy']+.9,.13);chime('slowAsc1',at['girl']+1.0,.10);chime('desc1',at['land']+.1,.13)
hm=[V+f'Membranophones/Struck Membranophones/Frame Drum/HDrumS_HitMuted_v2_rr{i}_Sum.wav' for i in(1,2)]
def tap(t,g=.2,i=0): x=load(hm[i%2]);put(sfx,x/np.abs(x).max(),t,g)
d=(en['table']-at['table'])/3
for i in range(3): whoosh(at['table']+i*d+.12,.16,.3,1400);tap(at['table']+i*d+.27,.26,i);whoosh(at['table']+i*d+.62,.13,.3,1200)
q=at['beans']+.6*(en['beans']-at['beans']);chime('fastAsc1',q,.12)
for i in range(11): put(sfx,env(bp(noise(.05),900,4200),.004,.04),at['beans2']+.12+i*.155+rng.uniform(-.02,.02),.42,rng.uniform(-.5,.5))
for i,s in enumerate([.1,.27,.44,.61,.78]): tap(at['witness']+s,.12,i)
b0=at['bells']+.36*(en['bells']-at['bells'])
for i,(f,g) in enumerate([('D4_ff_rr2',.34),('C4_ff_rr2',.24),('A#3_ff_rr1',.28),('D4_ff_rr2',.18)]): x=load(V+f'Idiophones/Struck Idiophones/Tubular Bells 1/chimes_{f}.wav')[:6*SR];x=x/np.abs(x).max();x*=np.exp(-np.arange(len(x))/SR/1.8)[:,None];put(sfx,x,b0+i*.62,g*.8,(-1)**i*.35)
x=noise(1.1);k=np.linspace(0,1,len(x))**2.2;put(sfx,hp(x,500)*k[:,None],at['flash']-1.1,.2);boom(at['flash'],.4);chime('desc1',at['flash'],.14)
for i in range(12): put(sfx,env(bp(noise(.13),2200,6000),.03,.07),at['theory']+.15+i*.16,.045)
st=at['theory2']+.5*(en['theory2']-at['theory2'])+.1;boom(st,.9);tap(st,.5)
for i in range(4): boom(at['ask']+1.3+i*1.15,.16+.05*i)
def rev(l,s): t=np.arange(int(l*SR))/SR;x=rng.normal(0,1,(len(t),2))*np.exp(-t*6.9/l)[:,None];x=lp(hp(x,180),4200);return x/np.sqrt((x**2).sum(0))
ir=rev(3.4,1);wet=np.stack([fftconvolve(mus[:,k],ir[:,k])[:len(mus)] for k in(0,1)],1);mus=mus*.75+wet*.42
ir=rev(2.0,2);wet=np.stack([fftconvolve(sfx[:,k],ir[:,k])[:len(sfx)] for k in(0,1)],1);sfx=sfx*.85+wet*.22
mus=mus[:N];sfx=sfx[:N];mus=mus/np.abs(mus).max()*.8
v=load('voice.wav');v/=np.abs(v).max();vo=np.zeros((N,2));i=int(TL['lead']*SR);vo[i:i+len(v)]=v[:N-i]
e=np.abs(vo).mean(1);w=int(.18*SR);e=np.convolve(e,np.ones(w)/w,'same');duck=1-.42*np.clip(e/.06,0,1);duck=np.convolve(duck,np.ones(int(.25*SR))/int(.25*SR),'same')
rms=lambda x:np.sqrt((x**2).mean());vr=np.sqrt((vo[np.abs(vo).max(1)>.02]**2).mean())
mus*=vr/rms(mus)*10**(-13/20);fade=np.ones(N);k=int(.9*SR);fade[-k:]=np.linspace(1,0,k)
def save(x,f):
    p=subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ac','2','-ar',str(SR),'-i','-',*f],input=(x*fade[:,None]).astype(np.float32).tobytes(),check=True)
mix=vo+(mus*duck[:,None])+sfx*.62
print('voice rms',20*np.log10(vr),'music',20*np.log10(rms(mus)),'sfx pk',np.abs(sfx).max(),'peak',np.abs(mix).max())
save(mix*.5,['-af','loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000','-c:a','aac','-b:a','192k','mix.m4a']);save(mus/np.abs(mus).max()*.7,['-b:a','192k','music.mp3'])
