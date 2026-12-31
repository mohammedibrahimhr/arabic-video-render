import numpy as np,cv2
from PIL import Image
im=np.asarray(Image.open('/mnt/user-data/uploads/Downloads/Gemini_Generated_Image_997ef2df194f26fe.jpeg').convert('L'))[770:935,410:505]
b=cv2.resize(im,None,fx=6,fy=6,interpolation=cv2.INTER_CUBIC);b=cv2.GaussianBlur(b,(0,0),3)
m=(b<56).astype(np.uint8);n,l,s,_=cv2.connectedComponentsWithStats(m);print(sorted(s[1:,4])[-4:])
k=1+np.argmax(s[1:,4]);m=(l==k).astype(np.uint8)
m=cv2.GaussianBlur(cv2.dilate(m,np.ones((7,7),np.uint8)).astype(np.float32),(0,0),3)>.5
ys,xs=np.where(m);m=m[ys.min():ys.max()+1,xs.min():xs.max()+1];Image.fromarray((m*255).astype(np.uint8)).save('trav.png');print(m.shape)
