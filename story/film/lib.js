const W=1080,H=1920,TAU=Math.PI*2;
const clamp=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)),lerp=(a,b,u)=>a+(b-a)*u,map=(x,a,b,c=0,d=1)=>c+(d-c)*clamp((x-a)/(b-a));
const ez=u=>{u=clamp(u);return u*u*(3-2*u)},eo=u=>1-Math.pow(1-clamp(u),3),ei=u=>Math.pow(clamp(u),3),back=u=>{u=clamp(u);const s=1.9;return 1+(s+1)*Math.pow(u-1,3)+s*Math.pow(u-1,2)};
const rnd=s=>{const x=Math.sin(s*127.1+311.7)*43758.5453;return x-Math.floor(x)};
const nz=(t,s=0)=>{const i=Math.floor(t),f=t-i;return lerp(rnd(i+s*57),rnd(i+1+s*57),f*f*(3-2*f))*2-1};
const hex=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16));
const mix=(a,b,u)=>{a=hex(a);b=hex(b);return '#'+a.map((v,i)=>Math.round(lerp(v,b[i],clamp(u))).toString(16).padStart(2,'0')).join('')};
const rgba=(h,a)=>{const v=hex(h);return `rgba(${v[0]},${v[1]},${v[2]},${a})`};
const INK='#1c1524';
let T=0,BOIL=0,RIM=null,SH='rgba(24,10,50,.30)';
const j=(k,a=2)=>(rnd(k*3.1+BOIL*7.7)-.5)*2*a;          // hand-drawn line boil
function vgrad(c,y0,y1,...st){const g=c.createLinearGradient(0,y0,0,y1);st.forEach((s,i)=>g.addColorStop(i/(st.length-1),s));return g}
function rgrad(c,x,y,r,a,b){const g=c.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,a);g.addColorStop(1,b);return g}
function glow(c,x,y,r,col,a=1){c.save();c.globalCompositeOperation='lighter';c.fillStyle=rgrad(c,x,y,r,rgba(col,a),rgba(col,0));c.fillRect(x-r,y-r,2*r,2*r);c.restore()}
function sliver(c,p,dx,dy,col){c.save();c.clip(p);const q=new Path2D();q.rect(-6000,-6000,12000,12000);q.addPath(p,new DOMMatrix([1,0,0,1,dx,dy]));c.fillStyle=col;c.fill(q,'evenodd');c.restore()}
function shp(c,p,fill,o={}){c.fillStyle=fill;c.fill(p);if(o.sh!==0)sliver(c,p,-(o.sh||22),-(o.sh||22)*.5,o.shc||SH);if(RIM&&o.rim!==0)sliver(c,p,o.rim||9,5,RIM);if(o.ln!==0){c.lineWidth=o.ln||6;c.strokeStyle=o.ink||INK;c.lineJoin=c.lineCap='round';c.stroke(p)}}
const P=f=>{const p=new Path2D();f(p);return p};
const ell=(x,y,a,b,r=0)=>P(p=>p.ellipse(x,y,a,b,r,0,TAU));
const rr=(x,y,w,h,r)=>P(p=>p.roundRect(x,y,w,h,r));
function cam(c,o,f){c.save();c.translate(540,960);c.scale(o.z||1,o.z||1);c.rotate(o.r||0);c.translate(-(o.x??540),-(o.y??960));f();c.restore()}
const lay=(o,p)=>({x:540+((o.x??540)-540)*p,y:960+((o.y??960)-960)*p,z:1+((o.z||1)-1)*p,r:o.r});

function limb(c,x0,y0,x1,y1,b,w,col,hand,skin){const mx=(x0+x1)/2+b,my=(y0+y1)/2+Math.abs(b)*.35;const d=()=>{c.beginPath();c.moveTo(x0,y0);c.quadraticCurveTo(mx,my,x1,y1)};c.lineCap='round';
 if(hand!==0){const h=ell(x1+(x1-mx)*.12,y1+(y1-my)*.12,w*.46,w*.46);shp(c,h,skin,{sh:7,rim:4})}
 d();c.lineWidth=w+11;c.strokeStyle=INK;c.stroke();d();c.lineWidth=w;c.strokeStyle=col;c.stroke()}

function face(c,r,o){const lx=(o.lx||0)*r*.26,ly=(o.ly||0)*r*.2,sk=o.skin,e=o.eye||1,bl=o.blink??((T*1.0+(o.seed||0)*1.7)%3.4<.11?0:1);
 const ex=r*.38,ey=r*.08+ly,ew=r*.155*e,eh=r*.215*e*bl*(o.squint||1);
 for(const s of[-1,1]){const x=lx+s*ex*(1-Math.abs(o.lx||0)*.12*(s*(o.lx||0)>0?1:-.4));
  if(eh<r*.04){c.beginPath();c.moveTo(x-ew,ey);c.quadraticCurveTo(x,ey+r*.08,x+ew,ey);c.lineWidth=r*.06;c.strokeStyle=INK;c.lineCap='round';c.stroke()}
  else{c.fillStyle='#fffdf2';c.strokeStyle=INK;c.lineWidth=r*.045;const p=ell(x,ey,ew,eh);c.fill(p);c.save();c.clip(p);const px=x+(o.lx||0)*ew*.45,py=ey+(o.ly||0)*eh*.45;c.fillStyle=o.iris||'#3a2a2a';c.beginPath();c.arc(px,py,ew*.78,0,TAU);c.fill();c.fillStyle='#120d16';c.beginPath();c.arc(px,py,ew*.46,0,TAU);c.fill();c.fillStyle='#fff';c.beginPath();c.arc(px-ew*.28,py-ew*.34,ew*.24,0,TAU);c.fill();c.restore();c.stroke(p)}
  const bw=o.brow||0,by=ey-r*.36-(o.browUp||0)*r*.14;c.beginPath();c.moveTo(x-s*-ew*1.25,by-bw*r*.0+(s>0?0:0)-r*.02*1);const inn=x-s*ew*1.1,out=x+s*ew*1.25;c.beginPath();c.moveTo(inn,by+bw*r*.13);c.quadraticCurveTo(x,by-r*.05,out,by-bw*r*.08);c.lineWidth=r*(o.browW||.075);c.strokeStyle=o.browC||INK;c.lineCap='round';c.stroke()}
 c.beginPath();c.moveTo(lx*1.25-r*.03,r*.22+ly);c.quadraticCurveTo(lx*1.35+r*.11,r*.33+ly,lx*1.2-r*.04,r*.37+ly);c.lineWidth=r*.05;c.strokeStyle=rgba(INK,.65);c.stroke();
 if(o.cheek){c.fillStyle=o.cheek;for(const s of[-1,1]){c.beginPath();c.ellipse(lx+s*r*.6,r*.38+ly,r*.15,r*.1,0,0,TAU);c.fill()}}
 const mx=lx*1.1,my=r*.58+ly,m=o.mouth||'flat';c.strokeStyle=INK;c.lineWidth=r*.06;c.lineCap='round';
 if(m==='talk'){const a=Math.abs(Math.sin(T*17+(o.seed||0)))*.6+Math.abs(Math.sin(T*9.3))*.4;c.fillStyle='#5b1a26';const p=ell(mx,my,r*.17,r*(.03+.14*a));c.fill(p);c.stroke(p)}
 else if(m==='o'){c.fillStyle='#5b1a26';const p=ell(mx,my+r*.03,r*.1,r*.14);c.fill(p);c.stroke(p)}
 else{const k={flat:0,smile:.13,sad:-.12}[m]*r;c.beginPath();c.moveTo(mx-r*.19,my-k*.5);c.quadraticCurveTo(mx,my+k,mx+r*.19,my-k*.5);c.stroke()}
 if(o.tear){const q=(T*.8)%1;c.fillStyle='rgba(190,235,255,.9)';for(const s of[-1,1]){c.beginPath();c.ellipse(lx+s*r*.42,r*(.32+q*.45),r*.05,r*.08,0,0,TAU);c.fill()}}
}
// o: x,y,s,kind(man|woman|boy|girl|monk|rich),skin,cloth,cloth2,hair,hat,L,R (hand targets),lean,bob,face opts
function person(c,o){const kid=o.kind==='boy'||o.kind==='girl',teen=o.grow||0;const sh=kid?lerp(-215,-330,teen):-375,hr=kid?lerp(94,88,teen):84,hw=kid?lerp(92,104,teen):128,sw=kid?lerp(58,72,teen):88;const br=Math.sin(T*2.2+(o.seed||0))*3;
 c.save();c.translate(o.x,o.y);c.scale((o.flip?-1:1)*(o.s||1),(o.s||1)*(o.sq||1));c.rotate((o.lean||0)+nz(T*.55,(o.seed||0)+40)*.022);
 const sk=o.skin||'#e8b48c',cl=o.cloth||'#7a5a3c';
 if(o.shadow!==0){c.fillStyle='rgba(15,8,30,.28)';c.beginPath();c.ellipse(0,4,hw*1.25,20,0,0,TAU);c.fill()}
 const st=o.walk?Math.sin(o.walk):0;
 for(const s of[-1,1]){const f=P(p=>{const fx=s*hw*.38+st*s*26,fy=-Math.max(0,st*s)*18;p.roundRect(fx-24,-46+fy,50,46,[10,18,12,12])});shp(c,f,o.boot||'#4a3428',{sh:8,rim:0})}
 const gx=nz(T*.9,(o.seed||0)+60)*9,gy=nz(T*1.1,(o.seed||0)+70)*9;let L=o.L||[-hw*.95,-150*(kid?.62:1)],R=o.R||[hw*.95,-150*(kid?.62:1)];if(!o.still){L=[L[0]+gx,L[1]+gy];R=[R[0]-gy,R[1]+gx]}const aw=kid?36:46;
 if(o.back)o.back(c);
 if(o.armsBehind){limb(c,-sw*.8,sh+42,L[0],L[1],-22,aw,o.cloth2||cl,1,sk);limb(c,sw*.8,sh+42,R[0],R[1],22,aw,o.cloth2||cl,1,sk)}
 const b=P(p=>{p.moveTo(-sw+j(1),sh+30+br);p.quadraticCurveTo(-sw*.7,sh-8+br,0,sh-10+br);p.quadraticCurveTo(sw*.7,sh-8+br,sw+j(2),sh+30+br);p.quadraticCurveTo(hw*.92,-150,hw+j(3)+st*10,-30);for(let i=1;i<6;i++)p.lineTo(lerp(hw,-hw,i/6)+st*8,-30+(i%2?10:-2)+j(i+4,1.5));p.lineTo(-hw+j(5)+st*10,-30);p.quadraticCurveTo(-hw*.92,-150,-sw+j(1),sh+30+br);p.closePath()});
 shp(c,b,cl,{sh:30});
 if(o.trim){c.save();c.clip(b);c.fillStyle=o.trim;c.fillRect(-300,-62,600,16);if(o.vtrim)c.fillRect(-11,sh,22,400);c.restore()}
 if(o.belt!==0){c.save();c.clip(b);c.fillStyle=o.belt||'#3a281e';c.fillRect(-300,sh*.52,600,kid?16:22);c.restore()}
 if(o.leafy){c.save();c.clip(b);for(let i=0;i<26;i++){const x=(rnd(i)-.5)*hw*2.2,y=lerp(-34,sh+30,rnd(i+50));c.fillStyle=rgba(o.leafy,.35+.35*rnd(i+9));c.beginPath();c.ellipse(x,y,17,8,rnd(i+3)*3,0,TAU);c.fill()}c.restore();c.lineWidth=6;c.strokeStyle=INK;c.stroke(b)}
 if(!o.armsBehind){limb(c,-sw*.85,sh+44+br,L[0],L[1],o.bL??-26,aw,o.cloth2||cl,1,sk);limb(c,sw*.85,sh+44+br,R[0],R[1],o.bR??26,aw,o.cloth2||cl,1,sk)}
 if(o.front)o.front(c);
 // head
 c.translate(0,sh-hr*.86+br*1.3);c.rotate((o.tilt||0)+nz(T*.6,o.seed||1)*.055);const r=hr,lx=(o.lx||0);
 const hair=o.hair||'#5a3a22';
 if(o.scarf){const l=1.1;shp(c,P(p=>{p.moveTo(-r*1.08,-r*.2);p.quadraticCurveTo(-r*1.25,r*.7,-r*.9,r*l);p.quadraticCurveTo(0,r*(l+.12),r*.9,r*l);p.quadraticCurveTo(r*1.25,r*.7,r*1.08,-r*.2);p.closePath()}),o.scarf,{sh:12})}
 else if(o.kind==='woman'||o.kind==='girl'){for(const q of[-1,1]){const sw=nz(T*.9,3+q)*7;shp(c,P(p=>{p.moveTo(q*r*.72,-r*.35);p.bezierCurveTo(q*r*1.45,-r*.1,q*r*1.42,r*.75,q*r*1.2+sw,r*1.12);p.quadraticCurveTo(q*r*.98+sw,r*1.22,q*r*.84+sw,r*1.05);p.bezierCurveTo(q*r*.95,r*.7,q*r*.8,r*.2,q*r*.72,-r*.35)}),mix(hair,'#000000',.12),{sh:9});shp(c,P(p=>{p.moveTo(q*r*.84+sw,r*1.12);p.lineTo(q*r*1.18+sw,r*1.18);p.quadraticCurveTo(q*r*1.22+sw,r*1.5,q*r*1.02+sw*1.5,r*1.62);p.quadraticCurveTo(q*r*.8+sw,r*1.42,q*r*.84+sw,r*1.12)}),hair,{sh:6});shp(c,rr(q*r*1.01+sw-r*.2,r*1.05,r*.4,r*.13,8),o.tie||'#e8c25a',{sh:3,ln:5,rim:0})}}
 if(o.hood)shp(c,ell(0,r*.02,r*1.24,r*1.26),o.hood,{sh:22});
 for(const s of[-1,1])if(!o.hood&&!o.scarf)shp(c,ell(s*r*.98-lx*r*.12,r*.14,r*.17,r*.23),sk,{sh:5,rim:0,ln:5});
 const hd=P(p=>{p.moveTo(-r*.96,-r*.1);p.bezierCurveTo(-r*1.02,r*.62,-r*.5,r*.98,0,r*.98);p.bezierCurveTo(r*.5,r*.98,r*1.02,r*.62,r*.96,-r*.1);p.bezierCurveTo(r*.94,-r*1.02,-r*.94,-r*1.02,-r*.96,-r*.1);p.closePath()});
 shp(c,hd,sk,{sh:17,rim:8,shc:o.skSh});
 if(o.beard){shp(c,P(p=>{p.moveTo(-r*.95,r*.12);p.quadraticCurveTo(-r*.95,r*1.25+j(9),0+lx*8,r*(1.3+(o.beardL||0))+j(8));p.quadraticCurveTo(r*.95,r*1.25,r*.95,r*.12);p.quadraticCurveTo(r*.7,r*.46,lx*r*.25+r*.2,r*.42);p.quadraticCurveTo(lx*r*.25,r*.34,lx*r*.25-r*.2,r*.42);p.quadraticCurveTo(-r*.7,r*.46,-r*.95,r*.12);p.closePath()}),o.beard,{sh:14})}
 face(c,r,{...o,browC:o.browC||mix(hair,'#000000',.25)});
 if(o.kind==='boy'||o.kind==='man'&&!o.hat)shp(c,P(p=>{p.moveTo(-r*1.02,r*.05);p.bezierCurveTo(-r*1.2,-r*1.25,r*1.2,-r*1.25,r*1.02,r*.05);const n=6;for(let i=0;i<=n;i++){const x=lerp(r*.95,-r*.95,i/n);p.lineTo(x+lx*8,-r*(i%2?.62:.36)+j(i+20,2)+Math.abs(x)*.12)}p.closePath()}),hair,{sh:14});
 if(o.kind==='woman'||o.kind==='girl'){if(o.scarf)shp(c,P(p=>{p.moveTo(-r*1.1,r*.2);p.bezierCurveTo(-r*1.25,-r*1.3,r*1.25,-r*1.3,r*1.1,r*.2);p.bezierCurveTo(r*.8,-r*.75,-r*.8,-r*.75,-r*1.1,r*.2);p.closePath()}),o.scarf,{sh:14});
  else shp(c,P(p=>{p.moveTo(-r*1.08,r*.3);p.bezierCurveTo(-r*1.25,-r*1.3,r*1.25,-r*1.3,r*1.08,r*.3);p.bezierCurveTo(r*.95,-r*.3,r*.5+lx*10,-r*.62,lx*r*.2,-r*.72);p.bezierCurveTo(-r*.5+lx*10,-r*.62,-r*.95,-r*.3,-r*1.08,r*.3);p.closePath()}),hair,{sh:14})}
 if(o.kind==='monk'){shp(c,P(p=>{p.moveTo(-r*1.05,r*.08);p.bezierCurveTo(-r*1.25,-r*.75,-r*.7,-r*.95,-r*.5,-r*.78);p.bezierCurveTo(-r*.2,-r*.55,r*.2,-r*.55,r*.5,-r*.78);p.bezierCurveTo(r*.7,-r*.95,r*1.25,-r*.75,r*1.05,r*.08);p.bezierCurveTo(r*.9,-r*.4,r*.5,-r*.5,0,-r*.46);p.bezierCurveTo(-r*.5,-r*.5,-r*.9,-r*.4,-r*1.05,r*.08);p.closePath()}),hair,{sh:10})}
 if(o.hat==='straw'){shp(c,ell(lx*8,-r*.52,r*1.55,r*.34,(o.hatR||0)),'#d9a441',{sh:14});shp(c,P(p=>{p.moveTo(-r*.8,-r*.58);p.bezierCurveTo(-r*.7,-r*1.45,r*.7,-r*1.45,r*.8,-r*.58);p.quadraticCurveTo(0,-r*.3,-r*.8,-r*.58)}),'#e8b855',{sh:18});c.beginPath();c.moveTo(-r*.8,-r*.62);c.quadraticCurveTo(0,-r*.34,r*.8,-r*.62);c.lineWidth=r*.13;c.strokeStyle='#8c3b2a';c.stroke()}
 if(o.hat==='cap'){shp(c,P(p=>{p.moveTo(-r*1.06,-r*.12);p.bezierCurveTo(-r*1.15,-r*1.35,r*1.15,-r*1.35,r*1.06,-r*.12);p.quadraticCurveTo(0,-r*.62,-r*1.06,-r*.12)}),o.hatC||'#7b2f3a',{sh:16})}
 if(o.hat==='rich'){shp(c,P(p=>{p.moveTo(-r*1.1,-r*.3);p.bezierCurveTo(-r*1.6,-r*1.35,r*.9,-r*1.7,r*1.5,-r*.75);p.bezierCurveTo(r*1.6,-r*.3,r*1.1,-r*.3,r*1.05,-r*.28);p.quadraticCurveTo(0,-r*.7,-r*1.1,-r*.3)}),'#6d1f3f',{sh:18});shp(c,ell(r*.1,-r*.62,r*.14,r*.14),'#f0c14b',{sh:4})}
 c.restore()}
const GREEN='#63c24a',GSK={skin:'#5fbf4b',skSh:'rgba(6,60,40,.42)',iris:'#1f6b3a',cheek:'rgba(30,120,60,.35)'};
const boy=o=>({kind:'boy',hair:'#2c5a35',cloth:'#3d6b5e',cloth2:'#4b7d6d',leafy:'#8fd68a',belt:'#24453c',boot:'#2f4a3a',eye:1.12,seed:5,...GSK,...o});
const girl=o=>({kind:'girl',hair:'#214d3a',cloth:'#5b4f86',cloth2:'#6d60a0',leafy:'#9fd6a0',belt:'#332a55',boot:'#2f4a3a',eye:1.15,seed:9,...GSK,...o});
const monk=o=>({kind:'monk',skin:'#e3b08a',cloth:'#4b3a33',cloth2:'#59463d',hair:'#8d8378',browC:'#7c7268',browW:.1,belt:'#c9b48a',seed:3,...o});
const farmer=(i,o)=>({kind:i%3==1?'woman':'man',skin:['#e2a878','#eebc96','#c98f63','#dca27a'][i%4],cloth:['#a4552f','#5d7486','#8a6a35','#6d4a5e'][i%4],cloth2:['#b8683d','#6d879b','#9c7b42','#80586f'][i%4],hair:['#4b2d1b','#7a4a25','#2e2320','#a5672f'][i%4],hat:i%3==1?null:i%3?'cap':'straw',hatC:['#7b2f3a','#3d5a4a','#5a4a7a'][i%3],scarf:i%3==1?['#d9c7a0','#c98a7a'][i%2]:null,beard:i%4==2?'#3a2a22':i%4==3?'#8b6a4a':null,seed:i*2.3+1,...o});

function wheat(c,y,n,h,col,seed,sway=1,x0=-150,x1=1230,part){for(let i=0;i<n;i++){const x=lerp(x0,x1,(i+rnd(i+seed))/n);let hh=h*(.8+.4*rnd(i*1.7+seed));const w=Math.sin(T*1.7+x*.006+seed)*22*sway+Math.sin(T*3.1+i)*4;let pu=0;if(part){const d=(x-part.x)/part.w;if(Math.abs(d)<1){pu=Math.sign(d||1)*(1-Math.abs(d))*part.p*150;hh*=1-.35*part.p*(1-Math.abs(d))}}
  const tx=x+w+pu,ty=y-hh;const cc=mix(col,i%3?'#fff0b0':'#7a3b12',.12+.2*rnd(i+seed*2));c.strokeStyle=cc;c.lineWidth=5;c.beginPath();c.moveTo(x,y+30);c.quadraticCurveTo(x+w*.2,y-hh*.5,tx,ty);c.stroke();c.fillStyle=cc;c.save();c.translate(tx,ty);c.rotate((w+pu)*.012);for(let k=0;k<4;k++){c.beginPath();c.ellipse(-6,-k*15,6,12,-.4,0,TAU);c.ellipse(6,-k*15-6,6,12,.4,0,TAU);c.fill()}c.restore()}}
function hill(c,y,a,f,s,col,b=H){c.beginPath();c.moveTo(-300,b+300);for(let x=-300;x<=1400;x+=30)c.lineTo(x,y+Math.sin(x*f+s)*a+Math.sin(x*f*2.3+s*2)*a*.4);c.lineTo(1400,b+300);c.closePath();c.fillStyle=col;c.fill()}
function tree(c,x,y,s,col,k=1){c.save();c.translate(x,y);c.scale(s,s);c.fillStyle=mix(col,'#1a1020',.5);c.fillRect(-12,-120,24,130);for(const[a,b,r]of[[0,-190,80],[-55,-150,56],[56,-148,58],[10,-255,54]]){c.fillStyle=col;c.beginPath();c.ellipse(a+nz(T*.5,k)*5,b,r,r*.92,0,0,TAU);c.fill()}c.restore()}
function house(c,x,y,s,o={}){c.save();c.translate(x,y);c.scale(s,s);shp(c,rr(-110,-130,220,130,4),o.wall||'#d8c29a',{sh:26,ln:5});c.strokeStyle='#5a3a26';c.lineWidth=10;for(const a of[-108,-36,36,108]){c.beginPath();c.moveTo(a,-130);c.lineTo(a,0);c.stroke()}c.beginPath();c.moveTo(-110,-66);c.lineTo(110,-66);c.stroke();shp(c,P(p=>{p.moveTo(-150,-118);p.lineTo(-70,-260);p.lineTo(74,-262);p.lineTo(150,-118);p.closePath()}),o.roof||'#8a5a2e',{sh:30,ln:5});c.fillStyle=o.win||'#3a2a2a';c.fillRect(-20,-52,40,52);c.fillRect(52,-112,36,34);c.fillRect(-90,-112,36,34);c.restore()}
function church(c,x,y,s,col){c.save();c.translate(x,y);c.scale(s,s);c.fillStyle=col;c.fillRect(-40,-250,80,250);c.fillRect(30,-120,170,120);c.beginPath();c.moveTo(-52,-248);c.lineTo(0,-400);c.lineTo(52,-248);c.fill();c.beginPath();c.moveTo(20,-118);c.lineTo(60,-190);c.lineTo(190,-190);c.lineTo(212,-118);c.fill();c.restore()}
function cloud(c,x,y,s,col){c.fillStyle=col;for(const[a,b,r]of[[0,0,70],[80,10,55],[-80,14,50],[30,-36,60],[-35,-30,48],[140,24,34],[-135,26,30]]){c.beginPath();c.ellipse(x+a*s,y+b*s,r*s*1.25,r*s*.7,0,0,TAU);c.fill()}}
function stars(c,n,a=1){for(let i=0;i<n;i++){c.fillStyle=`rgba(255,250,220,${a*(.4+.6*Math.abs(Math.sin(T*1.3+i)))})`;c.beginPath();c.arc(rnd(i)*W,rnd(i+400)*1000,1.5+2.6*rnd(i+90),0,TAU);c.fill()}}
function motes(c,n,col,sp=1,a=.8,up=1){for(let i=0;i<n;i++){const l=4+5*rnd(i),q=((T*sp+rnd(i+7)*l)%l)/l,x=rnd(i+20)*W+Math.sin(T+i)*50,y=up>0?H*(1.05-q*1.1):H*(q*1.1-.05),r=3+7*rnd(i+33);c.globalAlpha=a*Math.sin(q*Math.PI);glow(c,x,y,r*4,col,.6);c.fillStyle='#fff8d8';c.beginPath();c.arc(x,y,r*.45,0,TAU);c.fill()}c.globalAlpha=1}
function leaves(c,n,col,t,cx,cy,sp){for(let i=0;i<n;i++){const a=rnd(i)*TAU,d=1.1+t*sp*(.4+rnd(i+5)),x=cx+Math.cos(a)*d*260+Math.sin(t*2+i)*20,y=cy+Math.sin(a)*d*220-t*t*60;c.save();c.translate(x,y);c.rotate(t*3*(rnd(i+2)-.5)+i);c.globalAlpha=clamp(1.6-t*.7);shp(c,P(p=>{p.moveTo(-20,0);p.quadraticCurveTo(0,-17,22,0);p.quadraticCurveTo(0,17,-20,0)}),mix(col,'#eaffb0',rnd(i+8)*.5),{sh:5,ln:3,rim:0});c.restore()}c.globalAlpha=1}
function cow(c,x,y,s,k,o={}){c.save();c.translate(x,y);c.scale(s,s);const st=Math.sin(k);const bo=o.body||'#e9dcc4',sp=o.spot||'#6a4630';for(const[a,q]of[[-95,1],[-60,-1],[70,-1],[105,1]]){const f=st*q*22;shp(c,P(p=>{p.moveTo(a-14,-90);p.lineTo(a+16,-90);p.lineTo(a+13+f,0);p.lineTo(a-15+f,0);p.closePath()}),bo,{sh:8,ln:5,rim:0})}
 const b=P(p=>{p.moveTo(-140,-160);p.bezierCurveTo(-150,-240,120,-235,150,-190);p.bezierCurveTo(165,-90,110,-70,0,-72);p.bezierCurveTo(-120,-70,-150,-90,-140,-160)});shp(c,b,bo,{sh:24});c.save();c.clip(b);c.fillStyle=sp;for(const[a,q,r]of[[-60,-200,50],[60,-130,42],[-120,-110,30]]){c.beginPath();c.ellipse(a,q,r*1.2,r,.3,0,TAU);c.fill()}c.restore();c.lineWidth=6;c.strokeStyle=INK;c.stroke(b);
 c.beginPath();c.moveTo(-140,-180);c.quadraticCurveTo(-190,-130,-165+st*12,-70);c.lineWidth=9;c.stroke();const hb=Math.sin(k*1)*6;shp(c,P(p=>{p.moveTo(130,-235+hb);p.quadraticCurveTo(200,-265+hb,228,-200+hb);p.quadraticCurveTo(235,-140+hb,190,-140+hb);p.quadraticCurveTo(140,-150+hb,130,-235+hb)}),bo,{sh:12});shp(c,ell(212,-158+hb,26,20),'#d9a08c',{sh:5,ln:4});c.fillStyle=INK;c.beginPath();c.arc(184,-212+hb,8,0,TAU);c.fill();c.strokeStyle='#e8d9b0';c.lineWidth=11;c.beginPath();c.moveTo(150,-240+hb);c.quadraticCurveTo(140,-285+hb,165,-290+hb);c.stroke();shp(c,P(p=>{p.moveTo(140,-118+hb);p.lineTo(172,-118+hb);p.lineTo(180,-82+hb);p.lineTo(132,-82+hb);p.closePath()}),'#e0b040',{sh:7,ln:5});c.restore()}
function bean(c,x,y,s,r=0,g=1){c.save();c.translate(x,y);c.rotate(r);c.scale(s,s);const p=P(p=>{p.moveTo(-70,0);p.quadraticCurveTo(-30,-34,30,-24);p.quadraticCurveTo(70,-16,84,-30);p.quadraticCurveTo(80,20,20,24);p.quadraticCurveTo(-40,26,-70,0)});if(g)glow(c,0,0,130,'#9dff5a',.35*g);shp(c,p,'#7ed957',{sh:9,ln:5});c.fillStyle='rgba(235,255,190,.55)';for(const a of[-34,0,34]){c.beginPath();c.arc(a,0,11,0,TAU);c.fill()}c.restore()}
function vign(c,a=.55,col='10,5,22'){const g=c.createRadialGradient(540,900,500,540,960,1250);g.addColorStop(0,`rgba(${col},0)`);g.addColorStop(1,`rgba(${col},${a})`);c.fillStyle=g;c.fillRect(0,0,W,H)}
function rays(c,x,y,n,len,col,a){c.save();c.globalCompositeOperation='lighter';c.translate(x,y);for(let i=0;i<n;i++){const an=i/n*TAU+T*.05,w=.05+.05*rnd(i);c.fillStyle=rgrad(c,0,0,len,rgba(col,a*(.5+.5*Math.sin(T*.8+i))),rgba(col,0));c.beginPath();c.moveTo(0,0);c.lineTo(Math.cos(an-w)*len,Math.sin(an-w)*len);c.lineTo(Math.cos(an+w)*len,Math.sin(an+w)*len);c.fill()}c.restore()}
