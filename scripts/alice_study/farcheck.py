"""Every frame: is the far hand visible between the outer edges of her coat? Then a sheet of all frames.  farcheck.py out_prefix"""
import sys, io, re
from multiprocessing import Pool
import numpy as np
import body3, hands
from film import *
MOVES=[('quarter','walk'),('side','run'),('side','jab'),('side','hit'),('side','jump'),('side','attack_side'),('side','smash_forward')]
BOX=(-260,-200,800,740)
def pose(v,n,i): return clip(v,n,min(i/12,.999),**(dict(tails=18) if n=='run' else {}))
def one(a):
    v,n,i=a; q=pose(v,n,i); real=body3.draw_hand
    def marked(p,w,k):
        if k==0: return real(p,w,k)
        m=Pen(p.line,p.fine); real(m,w,k); p.out.append(re.sub(r'(fill|stroke)="#[0-9a-fA-F]+"',r'\1="#ff00ff"','<g id="farhand">'+''.join(m.out)+'</g>'))
    body3.draw_hand=marked; s=figure(Alice(),v,q); body3.draw_hand=real
    P=Placed(Alice(),v,q); im=np.asarray(picture(s,BOX,1)).astype(int); hit=(im[...,0]>200)&(im[...,1]<90)&(im[...,2]>200)
    # the region of the coat below the waist, moved with the trunk
    L,R=P.edges; m=Pen(1,1); m.shape([c(L['waist'][0]+6,120),(L['hip'][0]+5,L['hip'][1]),c(L['hem_side'][0]+6,L['hem_side'][1]-10),c(R['hem_side'][0]-6,R['hem_side'][1]-10),(R['hip'][0]-5,R['hip'][1]),c(R['waist'][0]-6,120)],'red',line=False)
    from body3 import OnTrunk
    t=Pen(1,1)
    with OnTrunk(t,P): t.out+=m.out
    reg=np.asarray(picture(''.join(t.out),BOX,1,bg='#000000')).astype(int).sum(2)>60
    return n,i,int(hit.sum()),int((hit&reg).sum()),picture(figure(Alice(),v,q),BOX,.36)
if __name__=='__main__':
    with Pool(6) as p: r=p.map(one,[(v,n,i) for v,n in MOVES for i in range(12)])
    w,h=r[0][4].size; o=Image.new('RGB',(w*12,h*len(MOVES)))
    for k,(n,i,a,b,im) in enumerate(r): o.paste(im,(i*w,k//12*h))
    for v,n in MOVES: print(n,'seen',[x[2] for x in r if x[0]==n],'inside coat',[x[3] for x in r if x[0]==n])
    o.save(sys.argv[1]+'_all.png'); print(o.size); sys.exit(any(x[3] for x in r))
