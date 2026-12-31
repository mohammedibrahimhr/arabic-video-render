import numpy as np,cv2,sys
from PIL import Image,ImageDraw,ImageFont
from fontTools.ttLib import TTFont
W,H,FPS,DUR=1080,1920,30,6.9
im=np.asarray(Image.open('/mnt/user-data/uploads/Downloads/Gemini_Generated_Image_997ef2df194f26fe.jpeg').convert('RGB')).astype(np.float32)
S=1024;yy,xx=np.mgrid[0:S,0:S].astype(np.float32);CX,CY=332.,433.5
lum=im@np.array([.3,.59,.11],np.float32)
# letters: bright connected shapes, stars and path excluded
a=np.clip((lum-120)/60,0,1);b=(lum>128).astype(np.uint8);b[(xx>733)&(yy>651)]=0;b[(xx>480)&(yy>668)]=0;b[yy>800]=0
b[(xx-CX)**2+(yy-CY)**2<60**2]=0
n,l,st,_=cv2.connectedComponentsWithStats(b)
keep=np.isin(l,[i for i in range(1,n) if st[i,4]>350]).astype(np.uint8)
m=a*cv2.GaussianBlur(cv2.dilate(keep,np.ones((5,5),np.uint8)).astype(np.float32),(0,0),1)
# keep only the solid part so path edge near the lam fades out
Image.fromarray((m*255).astype(np.uint8)).save('mask.png')
# remove dot + glow: sky colour from each row, letters kept on top
sky=im.copy()
for y in range(260,625):
    row=np.concatenate([im[y,135:175],im[y,428:448]]) if y<560 else im[y,135:175]
    ok=row[(row@np.array([.3,.59,.11])<np.median(row@np.array([.3,.59,.11]))+8)]
    sky[y]=ok.mean(0)
sky=cv2.GaussianBlur(sky,(0,0),3)+np.random.default_rng(1).normal(0,1.3,(S,S,1))
r=np.hypot(xx-CX,yy-CY);g=np.clip((165-r)/45,0,1)
near=cv2.dilate((m>.05).astype(np.uint8),np.ones((3,3)));lm=np.clip((lum-110)/70,0,1)*near
lc=np.array([197,226,208],np.float32)
patch=sky*(1-lm[...,None])+(lc*.55+im*.45)*lm[...,None]
nod=im*(1-g[...,None])+patch*g[...,None]
Image.fromarray(nod.clip(0,255).astype(np.uint8)).save('nodot.png')
# place in the tall frame
SC=800/S;X0,Y0=140,225
def place(x,bv=0):
    M=np.array([[SC,0,X0],[0,SC,Y0]],np.float32);return cv2.warpAffine(x,M,(W,H),flags=cv2.INTER_AREA,borderMode=cv2.BORDER_CONSTANT,borderValue=bv)
edge=np.array([10,38,56],np.float32);Y,X=np.mgrid[0:H,0:W].astype(np.float32)
base=np.ones((H,W,3),np.float32)*edge*(1.0-.28*np.abs(Y/H-.48)[...,None]*2)
R=np.hypot(X-(X0+512*SC),Y-(Y0+512*SC))/SC;cm=np.clip((511-R)/2.2,0,1)[...,None]
full=base*(1-cm)+place(nod)*cm;let=np.clip(place(m),0,1)[...,None]
letc=place(nod);dark=base*.55
DX,DY=X0+CX*SC,Y0+CY*SC;DR=35.5*SC
# sentence
for w in ['900']:
    f=TTFont(f'/home/claude/mohammedibrahimhr/arabic-video-render/public/fonts/cairo-arabic-{w}-normal.woff2');f.flavor=None;f.save('cairo.ttf')
fn=ImageFont.truetype('cairo.ttf',118);t='ده اللي نعرفه'
ti=Image.new('L',(W,H),0);d=ImageDraw.Draw(ti);TY=905
d.text((W/2+16,TY),t,font=fn,fill=255,anchor='ms',direction='rtl',language='ar');ta=np.asarray(ti).astype(np.float32)/255
xs=np.where(ta.max(0)>.5)[0];SX,SY,SR=xs.min()-30.,TY-12.,12.
ta=ta[...,None]
ease=lambda k:(lambda k:k*k*(3-2*k))(np.clip(k,0,1))
lerp=lambda a,b,k:a+(b-a)*k
YEL=np.array([238,250,176],np.float32);GLOW=np.array([214,240,110],np.float32);WHT=np.array([240,246,238],np.float32)
T=dict(text=.2,rise=1.25,top=2.1,fall=2.4,land=2.85)
TOPY=Y0+38
def dot(t):
    if t<T['rise']: return SX,SY,SR,ease((t-1.0)/.25)*.6
    if t<T['fall']:
        k=ease((t-T['rise'])/(T['top']-T['rise']));return lerp(SX,DX,k),lerp(SY,TOPY,k),lerp(SR,DR*.8,k),.6
    k=np.clip((t-T['fall'])/(T['land']-T['fall']),0,1)**2;return DX,lerp(TOPY,DY,k),lerp(DR*.8,DR,k),.6+.4*k
HD='/home/claude/lock/hd/assets/'
def txt(t,f,x,y,rtl,an='ms'):
    i=Image.new('L',(W,H));ImageDraw.Draw(i).text((x,y),t,font=ImageFont.truetype(HD+f[0],f[1]),fill=255,anchor=an,**({'direction':'rtl','language':'ar'} if rtl else {}))
    m=np.asarray(i);return ((cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((1,3),np.uint8)) if rtl else m).astype(np.float32)/255)[...,None]
ES='The Rest \u0131s a Mystery';EF=('Poppins_600SemiBold.ttf',88);ef=ImageFont.truetype(HD+EF[0],EF[1]);ex=(W-ef.getlength(ES))/2;EY=1165
EN=txt(ES,EF,ex,EY,False,'ls');IX=ex+ef.getlength('The Rest ')+ef.getlength('\u0131')/2;IY=EY+ef.getbbox('\u0131',anchor='ls')[1]-19;IR=11.
SL=txt('ده اللي نعرفه',('Cairo_400Regular.ttf',56),W/2,1275,True);CT=txt('تابعنا، ودوّر معانا',('Cairo_600SemiBold.ttf',60),W/2,1395,True)
def frame(t):
    lit=ease((t-T['land'])/1.0);D=np.hypot(X-DX,Y-DY);rad=lerp(-250,2100,np.clip((t-T['land'])/1.15,0,1)**1.3)
    rv=(1/(1+np.exp(-(rad-D)/75)))[...,None] if t>=T['land'] else 0
    f=dark*(1-rv)+full*rv
    nk=ease((t-T['rise']-.45)/.7)*(1-rv)*.62*let;f=f*(1-nk)+letc*nk
    x,y,r,g=dot(t);ap=ease((t-T['text'])/.3)
    tk=ap*(1-ease((t-T['rise']-.05)/.45));f=f*(1-ta*tk)+WHT*ta*tk
    D2=np.hypot(X-x,Y-y)
    pulse=1+.55*np.exp(-max(0,t-T['land'])*3.2) if t>=T['land'] else 1
    gl=(np.exp(-(D2/(r*1.75))**2)*.62*g*pulse+np.exp(-(D2/(r*4.5))**2)*.16*g*pulse)*ap
    f=f+(GLOW-f*.4)*gl[...,None].clip(0,1)
    c=np.clip(r+.5-D2,0,1)[...,None]*ap;col=lerp(WHT,YEL,np.clip(g/.6,0,1));f=f*(1-c)+col*c
    f=f+(WHT-f)*EN*ease((t-3.2)/.33);f=f+(np.array([168,186,182],np.float32)-f)*SL*ease((t-3.7)/.4);f=f+(WHT-f)*CT*ease((t-4.1)/.4)
    if t>3.3:                      # a spark leaves the landed dot and becomes the dot of the i
        q=ease((t-3.3)/.5);sx,sy=lerp(DX,IX,q),lerp(DY,IY,np.clip((t-3.3)/.5,0,1)**1.8);D3=np.hypot(X-sx,Y-sy)
        f=f+(GLOW-f*.4)*(np.exp(-(D3/(IR*2.4))**2)*.4)[...,None];c=np.clip(IR+.5-D3,0,1)[...,None];f=f*(1-c)+YEL*c
    f=f*ease(t/.25)
    return (f+(np.random.default_rng(int(t*1000)).random((H,W,1))-.5)*1.6).clip(0,255).astype(np.uint8)
if __name__=='__main__':
    if len(sys.argv)>1:
        ts=[.6,1.4,1.8,2.2,2.6,2.8,3.1,3.55,3.9,6.5]
        Image.fromarray(np.hstack([cv2.resize(frame(t),(216,384),interpolation=cv2.INTER_AREA) for t in ts])).save('cards.png');Image.fromarray(frame(6.5)).save('final.png');Image.fromarray(frame(3.0)).save('mid.png')
    else:
        import subprocess
        p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv','-c:v','libx264','-crf','10','-preset','fast','-pix_fmt','yuv444p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','card2.mp4'],stdin=subprocess.PIPE)
        for i in range(int(DUR*FPS)): p.stdin.write(frame(i/FPS).tobytes())
        p.stdin.close();p.wait()
