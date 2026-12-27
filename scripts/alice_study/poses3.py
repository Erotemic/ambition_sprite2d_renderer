"""Alice on her animations: joint angles from the clips of the rig of ``alice_v2``, on her own bones."""
import json,sys
from dataclasses import replace
from ambition_sprite2d_renderer.authoring.rigdoc import RigDocument
from alice import picture
from body3 import *
RIG={v:RigDocument(json.load(open(f'rig/alice_{n}.rig.json'))) for v,n in(('quarter','front_3q'),('side','side'))}
SCALE=230/46.9                 # her hip height in the two units
def clip(view,name,t,**more):
    """One moment of a clip, as a Pose."""
    w=RIG[view].solve(name,t)[0]; g=lambda n:w[n].angle; a=lambda s:(g(f'{s}_arm_u'),g(f'{s}_arm_l')); l=lambda s:(g(f'{s}_leg_u'),g(f'{s}_leg_l'),g(f'{s}_leg_foot')-35.4)
    q=Pose(lean=g('torso'),head=g('head'),root=((w['pelvis'].origin[0]-160)*SCALE,0),arms=(a('near'),a('far')),legs=(l('near'),l('far')),hands=('grasp','relaxed'),pole=(g('near_grip'),110)); return replace(q,**more)
STAND=Pose(arms=((108,122),(76,-28)),pole=(-86,160),hands=('grasp','grasp'),rolls=(150,300),letter=True,legs=((93,92,0),(86,90,0)))
LUNGE=Pose(lean=15,head=4,feet=((-158,30),(118,0)),arms=((148,24),(20,0)),pole=(-4,70),far_grip=112,hands=('grasp','grasp'),rolls=(165,20),tails=24,root=(0,66))
mood=lambda e,a=Alice(): replace(a,face=replace(F.Face(),**F.EXPRESSIONS[e]))
if __name__=='__main__':
    from PIL import Image
    s=1.12; B=(-150,-112,330,535); H=picture('',B,s).height; rows=[
      [('standing',mood('amused'),'quarter',STAND,(-150,-112,350,535)),('walk',mood('calm'),'quarter',clip('quarter','walk',.0),(-170,-112,365,535)),('walk',mood('calm'),'quarter',clip('quarter','walk',.25),(-170,-112,365,535)),('lunge',mood('determined'),'quarter',LUNGE,(-250,-112,610,535))],
      [('jab',mood('determined'),'side',clip('side','jab',.45),(-130,-112,520,535)),('run',mood('determined'),'side',clip('side','run',.1,tails=22),(-190,-112,480,535)),('hurt',mood('pained'),'side',clip('side','hit',.4),(-170,-170,330,593)),('jump',mood('surprised'),'side',clip('side','jump',.6,grounded=False,root=(0,-30)),(-170,-190,360,613))]]
    from PIL import ImageDraw,ImageFont; f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',22); W=0; out=[]
    for r in rows: ims=[(n,picture(figure(a,v,q),b,s*535/b[3])) for n,a,v,q,b in r]; out.append(ims); W=max(W,sum(i.width+8 for _,i in ims))
    o=Image.new('RGB',(W,(H+38)*2),(48,52,66)); d=ImageDraw.Draw(o)
    for y,ims in enumerate(out):
        x=0
        for n,i in ims: o.paste(i,(x,y*(H+38)+32)); d.text((x+6,y*(H+38)+4),n,font=f,fill='white'); x+=i.width+8
    o.save(sys.argv[1])
