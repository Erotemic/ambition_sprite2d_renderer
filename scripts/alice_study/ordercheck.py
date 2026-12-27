"""The two rules, on every moment: nothing of the far arm is seen on her body or head, and nothing covers the near arm.  ordercheck.py"""
import re, io, body3
import numpy as np
from multiprocessing import Pool
from moves import *
BX=(-300,-340,1000,800); MARK=lambda s,c: re.sub(r'(fill|stroke)="#[0-9a-fA-F]+"',rf'\1="{c}"',s)
real={n:getattr(body3,n) for n in('draw_arm','draw_hand','draw_shoulder_seam')}
def paint(which):
    def wrap(f):
        def g(p,v,i):
            m=Pen(p.line,p.fine); depth[0]+=1; f(m,v,i); depth[0]-=1; t=''.join(m.out); p.out.append(MARK(t,'#ff00ff') if i==which and not depth[0] else t)
        return g
    depth=[0]; body3.draw_arm=wrap(real['draw_arm']); body3.draw_hand=wrap(real['draw_hand'])
def restore(): [setattr(body3,k,f) for k,f in real.items()]
pic=lambda s: np.asarray(picture(s,BX,1)).astype(int); pink=lambda a:(a[...,0]>200)&(a[...,1]<90)&(a[...,2]>200)
def one(a):
    n,t=a; q,view=(clip(*n,t),n[0]) if isinstance(n,tuple) else at(n,t); al=Alice()
    paint(1); far=pink(pic(figure(al,view,q))); paint(0); body3.draw_shoulder_seam=lambda p,v:None; near=pink(pic(figure(al,view,q)))
    m=Pen(al.line,al.fine); v=Placed(al,view,q); body3.draw_arm(m,v,0); alone=pink(pic(''.join(m.out))); restore()
    v=Placed(al,view,q); b=Pen(al.line,al.fine)
    with OnTrunk(b,v): draw_coat(b,v)
    body=np.abs(pic(''.join(b.out))-np.array([112,122,146])).sum(2)>30
    # her face: nothing may cross it
    f=Pen(1,1); f.disc(14,-34,24,30,'red',0); face=np.abs(pic(f'<g transform="{v.head_at}"><g transform="translate({v.head} 0)">{"".join(f.out)}</g></g>')-np.array([112,122,146])).sum(2)>30
    pole=Pen(al.line,al.fine); two=v.pose.far_grip is not None
    if v.pole_at and not two: body3.draw_pole(pole,v)          # a two-handed pole is behind her head
    over=alone|(np.abs(pic(''.join(pole.out))-np.array([112,122,146])).sum(2)>30)
    # the shoulder seam may cover only the sleeve, never the forearm, the cuff or the hand
    m=Pen(al.line,al.fine)
    if view=='quarter': body3.draw_shoulder_seam(m,v)
    seam=np.abs(pic(''.join(m.out))-np.array([112,122,146])).sum(2)>30; m=Pen(al.line,al.fine); body3.draw_hand(m,v,0); body3.cuff(m,v,0); hand=np.abs(pic(''.join(m.out))-np.array([112,122,146])).sum(2)>30
    near=near&~(seam&hand)
    return str(n),t,int((far&body).sum()),int((alone&~near).sum()),int((over&face).sum())
if __name__=='__main__':
    N=24; todo=[n for n in MOVES]+[('quarter','walk'),('side','run'),('side','hit'),('side','jump')]
    with Pool(6) as p: r=p.map(one,[(n,min(i/N,.999)) for n in todo for i in range(N+1)])
    for n in todo:
        x=[k for k in r if k[0]==str(n)]; print(n,'far arm on her body: worst',max((k[2],round(k[1],2)) for k in x),'near arm covered: worst',max((k[3],round(k[1],2)) for k in x),'face covered: worst',max((k[4],round(k[1],2)) for k in x))
