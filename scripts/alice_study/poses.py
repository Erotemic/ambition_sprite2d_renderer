import json,sys
from dataclasses import replace
from PIL import Image
from ambition_sprite2d_renderer.authoring.rigdoc import RigDocument
import alice as A
rig=RigDocument(json.load(open('rig/alice_front_3q.rig.json'))); L={b['name']:b['length'] for b in rig.data['bones']} if hasattr(rig,'data') else {n:b.length for n,b in rig.build_skeleton().bones.items()}
def pose(clip,t): return {k:(b.origin[0],b.origin[1],b.angle) for k,b in rig.solve(clip,t)[0].items()}
def bend(p, chain, angles):
    """Turn the bones of a chain to world angles, joint after joint."""
    x,y,_=p[chain[0]]; p=dict(p)
    for n,t in zip(chain,angles):
        p[n]=(x,y,t); m=A.math.radians(t); x+=L[n]*A.math.cos(m); y+=L[n]*A.math.sin(m)
    return p,(x,y)
def stand():
    """Her stance: the pole planted beside her, a letter in the other hand."""
    p,(x,y)=bend(pose('idle',0),['near_arm_u','near_arm_l'],[122,128]); p['near_grip']=(x-2.6,y+2.6,-86)
    p,(x,y)=bend(p,['far_arm_u','far_arm_l'],[80,-22]); p['far_grip']=(x+3.6,y-2,-20)
    dx=3.2
    for n,s in(('near_leg',-1),('far_leg',1)):      # feet a little apart, both soles on the floor
        for q in('_l','_foot'): bx,by,t=p[n+q]; p[n+q]=(bx+s*dx*(.5 if q=='_l' else 1),285.99-4.63 if q=='_foot' else by,t)
        for q,e in(('_u','_l'),('_l','_foot')): a,b=p[n+q],p[n+e]; p[n+q]=(a[0],a[1],A.math.degrees(A.math.atan2(b[1]-a[1],b[0]-a[0])))
    return p
def shot(a,clip,t=0,box=(105,165,110,128),scale=5,**k): return A.picture(A.figure(a,stand() if clip=='stand' else pose(clip,t),L,**(dict(grip=43)|k if clip=='stand' else k)),box,scale)
def row(ims):
    o=Image.new('RGB',(sum(i.width for i in ims),max(i.height for i in ims))); x=0
    for i in ims: o.paste(i,(x,0)); x+=i.width
    return o
if __name__=='__main__':
    a=A.Alice(); face=lambda n: replace(a,face=replace(a.face,**A.FACES[n]))
    row([shot(face('amused'),'stand'),shot(a,'walk',.25,letter=False),shot(face('determined'),'attack_side',.5,letter=False,box=(115,165,140,128))]).save(sys.argv[1])
