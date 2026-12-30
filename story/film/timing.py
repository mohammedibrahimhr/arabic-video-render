import json,sys;sys.path.insert(0,'.')
import sound as S
name,sp=sys.argv[1],float(sys.argv[2]);LEAD=.25;TAIL=1.5
raw=json.load(open('/home/claude/arabic-video-render/story/cues.json'))
S.master(f'v/{name}.wav','voice.wav',sp);d=S.seconds_of('voice.wav');d0=S.seconds_of(f'v/{name}.wav')
import subprocess
# leading silence trimmed by master
o=subprocess.run(['ffmpeg','-i',f'v/{name}.wav','-af','silencedetect=n=-50dB:d=0.05','-f','null','-'],capture_output=True,text=True).stderr
off=0
if 'silence_start: 0' in o or 'silence_start: -' in o: off=max(0,float(o.split('silence_end: ')[1].split()[0])-.05)
h=[[(a-off)/sp,(b-off)/sp,w] for a,b,w in json.load(open(f'v/{name}.json'))]
a=S.align([{"id":i+1,"text_ar":c[0].replace('800','تمنميت')} for i,c in enumerate(raw)],h,d)
W=a['words']
for w in W: w['w']=w['w'].replace('تمنميت','800')
keyg=['وجلدهم أخضر!','فول أخضر.','الأخضر','أخضر.'];keyy=['مصدّقها.','نيّ!','ومات.','جايين منين؟','صوت أجراس…','مش متفقين.','بيتك؟','منهم؟','اقتنع.']
caps=S.captions([{"id":i+1} for i in range(len(raw))],W,keyg+keyy,LEAD,a['end'])
for c in caps:
    c['key']=('g' if 'خضر' in c['text'] else 'y') if c['key'] else ''
D=round(a['end']+LEAD+TAIL,2);sc=[]
for (t,n),c in zip(raw,a['cues']):
    at=0 if not sc else round(c['start']+LEAD-.12,3)
    if sc and sc[-1]['n']==n: continue
    sc.append({'n':n,'at':at})
cue=lambda i:round(a['cues'][i-1]['start']+LEAD-.12,3)
sc[0]['at']=1.7;sc.insert(0,{'n':'cold','at':0})
k=[s['n'] for s in sc].index('reveal2');T1=sc[k]['at'];word=next(w for w in W if w['w'].startswith('وبيتكلموا'));sc[k]['at']=round(word['at']+LEAD-.12,3);sc.insert(k,{'n':'clothes','at':T1})
k=[s['n'] for s in sc].index('ask');sc.insert(k+1,{'n':'askclose','at':cue(15)})
for i,s in enumerate(sc): s['end']=sc[i+1]['at'] if i+1<len(sc) else D
wipe={'field':'#2a1836','house':'#0a0a20','boy':'#080a1c','land':'#04201e','theory':'#4a2c18','you':'#2a1420','ask':'#1c1220'}
for s in sc: 
    if s['n'] in wipe: s['wipe']=wipe[s['n']]
open('time.js','w').write(f'const DUR={D},SC={json.dumps(sc)},CAPS={json.dumps(caps,ensure_ascii=False)};')
json.dump({'dur':D,'sc':sc,'lead':LEAD,'words':W},open('time.json','w'),ensure_ascii=False)
print(D,[(s['n'],s['at']) for s in sc]);print(' | '.join(c['text'] for c in caps))
