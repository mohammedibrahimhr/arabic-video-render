"""Gives a pale dot its approved orange back, frame by frame, before the locked engine sees the clip. The engine itself is not touched. go(source, result)"""
import cv2,numpy as np,subprocess,sys
def go(src,dst):
    c=cv2.VideoCapture(src);fps=c.get(5);W,H=int(c.get(3)),int(c.get(4))
    p=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s",f"{W}x{H}","-r",str(fps),"-i","-","-i",src,"-map","0:v","-map","1:a?","-c:v","libx264","-crf","12","-preset","medium","-pix_fmt","yuv420p","-c:a","copy",dst],stdin=subprocess.PIPE);miss=0
    while True:
        ok,f=c.read()
        if not ok:break
        h=cv2.cvtColor(f,cv2.COLOR_BGR2HSV);m=((h[...,2]>185)&(h[...,0]>=3)&(h[...,0]<30)&(h[...,1]>45)).astype('u1')
        m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((5,5),'u1'));n,l,s,ce=cv2.connectedComponentsWithStats(m)
        good=[k for k in range(1,n) if s[k][4]>500 and .45<s[k][2]/max(1,s[k][3])<2.2]
        if good:
            k=max(good,key=lambda k:s[k][4]);hull=cv2.convexHull(np.argwhere(l==k)[:,::-1].astype('i4'));r=np.sqrt(s[k][4]/np.pi)
            a=np.zeros((H,W),'f4');cv2.fillConvexPoly(a,hull,1);a=cv2.GaussianBlur(cv2.dilate(a,np.ones((5,5),'u1')),(0,0),2)
            hf=h.astype('f4');v=hf[...,2:]/255;ball=np.array([26,148,255],'f4')*(.45+.6*v)+np.array([70,55,0],'f4')*np.clip(v-.93,0,1)*6
            d=np.hypot(*(np.indices((H,W))[::-1]-ce[k][:,None,None]));halo=np.clip(1-(d-r)/(2.2*r),0,1)*((h[...,0]<30)|(h[...,0]>174))*np.clip((hf[...,1]-35)/40,0,1)
            hs=hf.copy();hs[...,1]=np.clip(hs[...,1]*1.9,0,255);hs[...,0]=np.where(halo>0,13,hs[...,0]);hal=cv2.cvtColor(hs.astype('u1'),cv2.COLOR_HSV2BGR).astype('f4')
            o=f.astype('f4');q=(halo*.8)[...,None];o=o*(1-q)+hal*q;o=o*(1-a[...,None])+ball*a[...,None];f=np.clip(o,0,255).astype('u1')
        else: miss+=1
        p.stdin.write(f.tobytes())
    p.stdin.close();p.wait();print(dst,'frames without a dot',miss)

