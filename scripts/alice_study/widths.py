import numpy as np
from facesheet import *
def arr(im): return np.asarray(im.convert('RGB')).astype(int)
def skin(a): return (a[...,0]>200)&(a[...,1]>150)&(a[...,1]<215)&(a[...,2]>110)&(a[...,2]<180)&(a[...,0]-a[...,2]>50)
def fig(a): bg=np.median(a[:6].reshape(-1,3),axis=0); return np.abs(a-bg).sum(-1)>70
def span(m): 
    x=np.where(m)[0]; return (x.max()-x.min()) if len(x) else 0
def table(ref,mine,rows,k,mask,tag):
    print(tag); 
    for n,y0,y1,box in rows:
        r=[]
        for a in (ref,mine):
            yy=range(round((y0+106)*k),round((y1+106)*k)); r.append(np.median([span(mask(a)[y,round((box[0]+100)*k):round((box[1]+100)*k)]) for y in yy])/k)
        print(f'  {n:22s} ref {r[0]:6.1f} mine {r[1]:6.1f}  {100*(r[1]/max(r[0],1e-6)-1):+5.1f}%')
k=3.0
def refcrop(path,cx,chin,u,h=534): 
    im=Image.open(path).convert('RGB'); return arr(im.crop((round(cx-100*u),round(chin-106*u),round(cx+100*u),round(chin+(h-106)*u))).resize((round(200*k),round(h*k)),Image.LANCZOS))
def mine(v,h=534): return arr(picture(figure(Alice(),v),(-100,-106,200,h),k,'#d9dbe2'))
heads=[('hair, top third',-85,-75,(-70,70)),('hair, eyes',-45,-40,(-70,70)),('hair, widest',-34,-28,(-70,70)),('hair, ends',-12,-8,(-70,70))]
face=[('face, eyes',-35,-33,(-34,46)),('face, nose',-29,-26,(-34,46)),('face, mouth',-20,-18,(-34,46)),('face, jaw',-9,-7,(-34,46))]
for v,cx in(('front',367),('quarter',985-6)):
    a,b=refcrop('ref_b.png',cx,431,4.11,134),mine(v,134); table(a,b,heads,k,fig,f'HEAD SHEET {v}'); table(a,b,face,k,skin,'')
body=[('shoulders',42,46,(-75,75)),('waist (with arms)',97,101,(-90,90)),('coat hem',196,200,(-64,66)),('thighs',228,232,(-64,66)),('knees',262,266,(-64,66)),('boots top',325,330,(-70,70)),('soles',404,408,(-80,80))]
for v,cx in(('front',275),('quarter',597),('side',935)):
    a,b=refcrop('turnaround.webp',cx,203,1.78),mine(v); table(a,b,heads+body,k,fig,f'TURNAROUND {v}'); table(a,b,face,k,skin,'')
