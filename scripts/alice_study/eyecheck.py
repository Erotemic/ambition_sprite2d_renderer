import sys
from facesheet import *
def sheet(path):
    k=4.11; s=14; rows=[]
    r=Image.open('ref_b.png').convert('RGB')
    for v,cx,x0,x1,dx in(('front',367,-32,32,0),('quarter',985,-14,42,1.5),('side',1628,2,44,8)):
        a=r.crop((round(cx+x0*k),round(431-60*k),round(cx+x1*k),round(431-26*k))).resize(((x1-x0)*s,34*s),Image.LANCZOS)
        b=picture(figure(Alice(),v),(x0+dx,-60,x1-x0,34),s,'#d3d5da'); rows.append((a,b))
    o=Image.new('RGB',(64*s*2+10,34*s*3+20),'white')
    for i,(a,b) in enumerate(rows): o.paste(a,(0,i*(34*s+10))); o.paste(b,(64*s+10,i*(34*s+10)))
    o.save(path)
sheet(sys.argv[1])
