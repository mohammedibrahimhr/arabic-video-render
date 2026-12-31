# The music of this film: a lonely D minor over open sea; it thins out for the radio and stops for the open microphone.
def dens(t):
    for a,b in[('cold',0),('hook',1),('hook2',2),('report',2),('plane',3),('ask',1),('tower',1),('pass',2),('game',3),('green',2),('vanish',0),('back',2),('engine',3),('intent',1),('last',1),('mic',0),('search',2),('flap',1),('theory',3),('verdict',1),('you',2),('end',1)]:
        if at[a]<=t<en[a]: return b
    return 1
E8=.375;BAR=8*E8
ch={'Dm':[38,50,57,62,65],'Bb':[34,46,53,58,62],'F':[41,53,57,60,65],'C':[36,48,55,60,64],'Gm':[43,50,55,58,62],'A':[33,45,52,57,61],'Am':[33,45,52,57,60]}
prog=['Dm','Dm','Bb','Gm','Dm','F','C','Dm','Bb','Gm','A','Dm','Bb','Gm','A','Dm','Dm','Bb','Gm','Dm','F','C','Bb','A','Dm','Bb','A','Dm','Dm','Dm']
pat=[1,2,3,4,3,2,3,2]
quiet=lambda t:at['mic']-.1<t<at['search']-.2                       # nothing plays under the open microphone
for b,c in enumerate(prog):
    t0=b*BAR+.02;n=ch[c]
    if t0>D-1.2: break
    if quiet(t0): continue
    l=min(BAR+1.3,at['mic']+.4-t0+.4) if t0<at['mic']<t0+BAR+1 else BAR+1.3
    pad(n[1:],t0-.4,max(2.4,l),1.0 if dens(t0+.5)!=1 else .75);play(n[0],t0,.62,min(3.4,l))
    for i in range(8):
        t=t0+i*E8;q=dens(t)
        if quiet(t): continue
        if q==3 or q==2 and i%2==0 or q==1 and i in(0,4): play(n[pat[i]]+(12 if q>=2 and i in(3,) else 0),t,[.5,.38,.44,.5][min(i%4,3)]*(.8 if q==3 else .9),2.4)
mel=[(1,[(0,69),(4,65)]),(2,[(0,70),(3,69),(5,65)]),(4,[(0,69),(2,74),(5,72),(6,69)]),(5,[(0,72),(3,69),(6,67)]),(8,[(0,70),(2,74),(4,77),(6,74)]),(9,[(0,74),(3,70),(6,67)]),(12,[(0,70),(3,69),(6,65)]),(13,[(0,67),(2,70),(4,74)]),(15,[(0,69),(4,65)]),(20,[(0,69),(3,72),(6,69)]),(21,[(0,67),(4,64)]),(23,[(0,69),(2,73),(5,76)]),(24,[(0,77),(3,74),(5,72),(6,69)]),(26,[(0,69),(3,73),(6,76)]),(27,[(0,74),(4,69)]),(28,[(0,65),(4,69)])]
for b,ns in mel:
    for e,m in ns:
        t=b*BAR+e*E8
        if t<D-1.6 and not quiet(t): play(m,t,.92,3.6)
for m,t,l in[(74,.2,5),(81,at['hook2'],5),(74,at['pass'],4),(77,at['green'],4),(81,at['vanish']+.9,3),(74,at['back'],4),(81,at['last']+2.6,5),(74,at['search']+3,4),(77,at['flap'],5),(74,at['end']-1,4)]: glass(m,t,l,.045)
# ---- effects
L=TL['lead'];w=TL['words'];say=lambda k,n=0:[x['at'] for x in w if x['w'].startswith(k)][n]+L
for s in TL['sc']:
    if s.get('wipe'): whoosh(s['at'],.32)
def hum(t0,t1,g,f0=92,wob=0):                                          # a small propeller engine
    l=t1-t0;tt=np.arange(int(l*SR))/SR;f=f0*(1+.02*np.sin(tt*3.1));ph=2*np.pi*np.cumsum(f)/SR;x=sum(np.sin(k*ph)/k**1.15 for k in range(1,9))*(1+.35*np.sin(ph/2))
    if wob: gate=(np.sin(tt*9)+np.sin(tt*23)>.15).astype(float);k=int(.012*SR);x*=np.convolve(gate,np.ones(k)/k,'same')*.85+.15
    x=lp(np.stack([x,x],1),900);x=x/np.abs(x).max();e=np.minimum(1,np.minimum(tt/.25,(l-tt)/.3)).clip(0,1);put(sfx,x*e[:,None],t0,g)
def thing(t0,t1,g,f=196):                                               # its sound: two glassy tones that never settle
    l=t1-t0;tt=np.arange(int(l*SR))/SR;v=np.sin(tt*5.2)*3;x=np.sin(2*np.pi*(f*tt)+v)+.7*np.sin(2*np.pi*(f*1.503*tt)-v*.8)+.35*np.sin(2*np.pi*(f*2.98*tt)+v*1.7);e=np.minimum(1,np.minimum(tt/.35,(l-tt)/.35)).clip(0,1);put(sfx,np.stack([x*(.6+.4*np.sin(tt*2)),x*(.6-.4*np.sin(tt*2))],1)*e[:,None]/2,t0,g)
def click(t,g=.3): put(sfx,env(bp(noise(.05),1400,6000),.002,.03),t,g)
def static(t0,t1,g): put(sfx,env(bp(noise(t1-t0),1100,3800),.06,.12),t0,g)
thing(.1,1.75,.20);boom(.44,.6);whoosh(.5,.5,.9,500)
for a,g in[('hook',.075),('hook2',.07),('plane',.07),('ask',.045),('pass',.075),('game',.075),('green',.045),('vanish',.07),('back',.05)]: hum(at[a],en[a],g)
hum(at['engine'],en['engine'],.15,84,1);hum(at['last'],en['last'],.075,80,1)
n1=say('طيارة!')-.72;thing(at['hook2']+.3,at['report'],.10);boom(n1,.9);chime('fastAsc1',n1-.05,.12)
for a in('ask','tower','intent'): click(at[a]+.08);static(at[a]+.05,at[a]+.35,.10);click(en[a]-.12,.2)
tap(at['report']+.32,.4);boom(at['report']+2.02,.55);tap(at['report']+2.02,.5)
p=say('وعدّت');thing(at['pass'],p+1.7,.10,165);whoosh(p+.35,.85,1.7,420);boom(p+.15,.6)
thing(at['game'],en['game'],.13,220)
for i in range(6): whoosh(at['game']+.35+i*.55,.26,.4,900+150*i)
g0=say('نور');thing(at['green'],at['vanish'],.12);boom(g0,.6);chime('slowAsc1',g0-.1,.13)
v0=say('اختفت');thing(at['vanish'],v0+.05,.15,247);whoosh(v0,.6,.35,1800);boom(v0+.02,.45);chime('desc1',v0+.05,.12)
b0=say('رجعت');thing(b0-.2,en['engine'],.14,185);boom(b0+.2,.75);whoosh(b0+.1,.4,.6,700)
o0=say('هي',0);thing(o0-.1,at['mic'],.15);n2=say('ودي',1);boom(n2,.7)
for i in range(6): boom(at['last']+.6+i*1.05,.14+.05*i)
# the open microphone: tape hiss, then metal scraping in broken bursts, then nothing
q=say('صوت');z=say('سكوت')+.02;static(at['mic'],z,.035);click(at['mic']+.05,.35)
for i in range(26):
    t=q+.1+i*.098+rng.uniform(-.02,.02)
    if t<z-.1: put(sfx,env(bp(noise(.075),700+900*rng.random(),2600+2600*rng.random()),.003,.05),t,.55*rng.uniform(.5,1),rng.uniform(-.4,.4))
tt,ph=tone(1310,z-q);x=np.sin(ph+4*np.sin(tt*31))*.5+np.sin(ph*1.47+3*np.sin(tt*19))*.4;x*=(np.sin(tt*38)>-.1);put(sfx,env(lp(np.stack([x,x],1),4200),.04,.02),q+.05,.075)
click(z,.5);boom(z+.02,.5)
sea=lambda t0,t1,g,f=620:put(sfx,env(lp(hp(noise(t1-t0),120),f),.7,.9),t0,g)
sea(at['hook'],en['hook'],.07);sea(at['search'],en['search'],.17)
for i in range(4): tap(at['search']+.35+(i+1)*.31,.28,i)
sea(at['flap'],en['flap'],.10,900)
for i in range(2): x=noise(2.6);k=np.linspace(0,1,len(x));put(sfx,lp(hp(x,200),1500)*np.sin(np.pi*k)[:,None]**2,at['flap']+.2+i*2.5,.3)
tap(say('حتة')+.15,.35);boom(say('ومحدش')+.05,.3)
for i in range(4): chime('fastAsc1',say('كواكب')-.3+i*.17,.05)
for i in range(10): click(say('وتاه')+.05+i*.15,.12)
for i in range(9): put(sfx,env(bp(noise(.05),1800,5200),.003,.03),at['verdict']+.2+i*.15,.10)
u=say('ماتحددش')+.02;boom(u,.95);tap(u,.55)
y=say('دي',0) if False else at['you']+2.55;static(y,y+1.5,.06);click(y,.4);thing(y,D,.075)
boom(at['end'],.4)
