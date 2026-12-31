# The music of this film: chords, density per scene, melody, and the effect hits. Runs between instruments.py and master.py.
E8=.375;BAR=8*E8
ch={'Dm':[38,50,57,62,65],'Bb':[34,46,53,58,62],'F':[41,53,57,60,65],'C':[36,48,55,60,64],'Gm':[43,50,55,58,62],'A':[33,45,52,57,61],'D':[38,50,57,62,66],'Am':[33,45,52,57,60]}
prog=['Dm','Bb','Gm','F','C','Dm','Bb','A','Dm','Bb','Gm','Dm','F','C','Bb','Gm','A','Bb','C','Dm','Bb','A','Dm','Dm']
# arpeggio density per bar: 0 silence, 1 sparse, 2 half notes moving, 3 full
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
for m,t,l in[(74,.2,6),(77,9,5),(74,at['reveal']+1.4,4),(81,at['boy'],3),(77,at['land'],5),(81,at['land']+1.5,6),(74,at['bells'],3.4),(74,at['end']-1,4)]: glass(m,t,l,.045)
# ---- effects
for s in TL['sc']:
    if s.get('wipe'): whoosh(s['at'],.32)
for i in range(16): 
    t=1.8+i*.17
    if t<at['hook']+.52*(en['hook']-at['hook']): put(sfx,env(bp(noise(.11),2600,7000),.02,.06),t,.05*rng.uniform(.6,1.2),.2)
put(sfx,env(lp(hp(noise(at['house']-at['field']),160),720),.8,.9),at['field'],.16)
put(sfx,env(lp(hp(noise(D-at['you']),160),620),.8,.9),at['you'],.14);put(sfx,env(lp(hp(noise(en['flash']-at['flash']),160),720),.2,.6),at['flash'],.14)
for i in range(4): put(sfx,env(bp(noise(.22),1800,6000),.1,.1),at['field']+.35+i*.98,.14,(-1)**i*.4)
hit=at['reveal']+.42*(en['reveal']-at['reveal']);whoosh(hit,.35,.9,700);boom(hit,.85)
boom(.44,.55);chime('fastAsc1',.40,.13);whoosh(.40,.2,.5,800);whoosh(1.72,.2,.35,1000)
chime('fastAsc1',hit-.05,.16);chime('slowDesc1',at['boy']+.9,.13);chime('slowAsc1',at['girl']+1.0,.10);chime('desc1',at['land']+.1,.13)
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
