"""Locked: room sound, narrator over music (music 13 dB lower and ducked), loudness -14 LUFS."""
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

