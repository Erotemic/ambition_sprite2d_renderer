import sys
from poses3 import *
from multiprocessing import Pool
B=dict(walk=(-170,-112,365,535),run=(-190,-112,480,535),jab=(-150,-112,540,535),lunge=(-255,-112,620,535))
def lunge(i):
    k=[0,0,-.12,-.18,.55,1,1.03,1,1,.8,.45,.15][i]; return figure(mood('determined' if i<4 or i>8 else 'angry'),'quarter',blend(READY,LUNGE,k))
def frame(a):
    n,i=a
    if n=='walk': return picture(figure(mood('calm'),'quarter',clip('quarter','walk',i/12)),B[n],.75)
    if n=='run': return picture(figure(mood('determined'),'side',clip('side','run',i/12,tails=18)),B[n],.75)
    if n=='jab': return picture(figure(mood('determined'),'side',clip('side','jab',min(i/11,.999))),B[n],.75)
    return picture(lunge(i),B[n],.75)
if __name__=='__main__':
    names=['walk','run','jab','lunge']
    with Pool(5) as p: fr=p.map(frame,[(n,i) for n in names for i in range(12)])
    rows=[fr[k*12:(k+1)*12] for k in range(4)]; W=sum(r[0].width+6 for r in rows); H=rows[0][0].height; out=[]
    for i in range(12):
        o=Image.new('RGB',(W,H),(48,52,66)); x=0
        for r in rows: o.paste(r[i],(x,0)); x+=r[i].width+6
        out.append(o)
    out[0].save(sys.argv[1],save_all=True,append_images=out[1:],duration=85,loop=0)
    o=Image.new('RGB',(W,H*4)); [o.paste(out[i],(0,n*H)) for n,i in enumerate((0,3,6,9))]; o.save(sys.argv[2])
