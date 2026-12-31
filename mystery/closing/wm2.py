import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
S=4;A='/home/claude/lock/hd/assets/';W,H=520,150
f=ImageFont.truetype(A+'Poppins_600SemiBold.ttf',35*S);g=ImageFont.truetype(A+'Cairo_700Bold.ttf',62*S);t='The Rest \u0131s a Mystery'
im=Image.new('L',(W*S,H*S));d=ImageDraw.Draw(im);dy=Image.new('L',im.size);e=ImageDraw.Draw(dy)
tr=Image.open('trav.png');h=58*S;iw=int(tr.width*h/tr.height);tr=tr.resize((iw,h),Image.LANCZOS)
tw=f.getlength(t);gap=13*S;x=(W*S-(iw+gap+tw))/2;by=88*S;im.paste(tr,(int(x),int(by-h+9*S)))
tx=x+iw+gap;d.text((tx,by),t,font=f,fill=255,anchor='ls')
ix=tx+f.getlength('The Rest ')+f.getlength('\u0131')/2;iy=by+f.getbbox('\u0131',anchor='ls')[1]-7.5*S;q=3.7*S;e.ellipse([ix-q,iy-q,ix+q,iy+q],fill=255)
R=lambda m:m.resize((W,H),Image.LANCZOS)
im,dy=R(im),R(dy);both=np.maximum(np.asarray(im),np.asarray(dy)).astype(float);b=Image.fromarray(both.astype(np.uint8))
s=np.clip(np.asarray(b.filter(ImageFilter.GaussianBlur(10))).astype(float)*.8+np.asarray(b.filter(ImageFilter.GaussianBlur(3))).astype(float)*.5,0,190)
sh=Image.new('RGBA',(W,H),(8,14,24,0));sh.putalpha(Image.fromarray(s.astype(np.uint8)))
for m,c in((im,(255,255,255)),(dy,(226,245,120))):
    l=Image.new('RGBA',(W,H),c+(0,));l.putalpha(m.point(lambda v:int(v*.88)));sh=Image.alpha_composite(sh,l)
sh.save('wm2.png');b=Image.new('RGBA',(W,H),(196,170,120,255));b.alpha_composite(sh);c=Image.new('RGBA',(W,H),(40,50,80,255));c.alpha_composite(sh);z=Image.new('RGB',(W*2,H*2));z.paste(b.resize((W*2,H*2)).convert('RGB').crop((0,0,W*2,H*2)));z.save('wmA.png');c.resize((W*2,H*2)).save('wmB.png')
