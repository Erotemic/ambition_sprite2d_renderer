"""Every clip of the old rig on the new Alice, 4 moments each.  catalog.py out_prefix"""
import sys
from multiprocessing import Pool
from PIL import ImageDraw, ImageFont
from poses3 import *
AWAY={'grab','grab_dash','grab_hold','grab_release','pummel','throw_forward','throw_back','throw_up','throw_down','grabbed','grabbed_pummel','grab_escape','climb','ledge_grab','ledge_climb','ledge_getup','ledge_roll','wall_grab','wall_slide','swim','sleep'}
AIR=lambda n: any(k in n for k in('jump','fall','air','launch','tumble','hover','float','ledge','wall','swim','meteor','dive','elliptic','blink','tech','hit_air','climb'))
def one(a):
    v,n,t=a
    try:
        r=RIG[v]; w=r.solve(n,t)[0]; more={}
        # a clip in the air, on the floor or in a roll keeps the height and turn of the old hips
        dy=(w['pelvis'].origin[1]-r.solve('idle',0)[0]['pelvis'].origin[1])*SCALE; low=dy>60 or abs((w['torso'].angle+180)%360-180)>50
        more['grounded']=not AIR(n) and not low
        if not more['grounded']: more['root']=((w['pelvis'].origin[0]-160)*SCALE,dy)
        if n in AWAY: more['pole']=None; more['hands']=('loose','loose')
        return n,t,picture(figure(Alice(),v,clip(v,n,t,**more)),(-330,-260,760,760),.2)
    except Exception as e: return n,t,repr(e)[:80]
if __name__=='__main__':
    side=list(RIG['side'].data['clips']); q=[n for n in RIG['quarter'].data['clips'] if n not in side]
    todo=[('side',n) for n in side]+[('quarter',n) for n in q]; T=(0,.3,.55,.85)
    with Pool(6) as p: r=p.map(one,[(v,n,t) for v,n in todo for t in T],chunksize=8)
    bad={x[0]:x[2] for x in r if isinstance(x[2],str)}; print(len(todo),'clips; failed:',bad)
    c=152; f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',12); per=30; cols=3
    for s in range(0,len(todo),per):
        o=Image.new('RGB',(cols*(4*c+8),(per//cols)*(c+16)),(30,32,40)); d=ImageDraw.Draw(o)
        for i,(v,n) in enumerate(todo[s:s+per]):
            x,y=i%cols*(4*c+8),i//cols*(c+16); d.text((x+4,y+1),n,font=f,fill='white')
            for k in range(4):
                im=r[(s+i)*4+k][2]
                if not isinstance(im,str): o.paste(im,(x+k*c,y+16))
        o.save(f'{sys.argv[1]}{s//per}.png'); print(o.size)
