"""Environment trap artwork: emitters, trigger plates, burst pods, signals.

These are presentation-only state variants. A warning animation never spawns a
shot or decides whether a trigger is armed. Projectiles use the existing sheet
consumer, and a cannon borrows the existing History fort cannon drawing.
The prop consumer samples idle sheets, so state variants are separate targets.
No ground shadows or baked travel motion.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache, partial
from pathlib import Path
from typing import Callable
import math

from PIL import Image
from ...authoring.common_draw import Canvas
from ...authoring.sheet_build import build_sheet, write_canonical
from ...core.curves import catmull_rom_path
from . import history_gold_coast_props as fort

INK = '#2c2930'
TAU = math.tau
N = 12
MS = 90
ROT = {'right': None, 'up': Image.Transpose.ROTATE_90,
       'left': Image.Transpose.ROTATE_180, 'down': Image.Transpose.ROTATE_270}


def rect(c, x, y, X, Y, fill, edge=None, w=1):
    c.poly([(x,y),(X,y),(X,Y),(x,Y)],fill,edge,w)


def curve(c, pts, color, width=1.5, closed=False):
    c.line(catmull_rom_path(pts, closed=closed, steps=6),color,width,closed=closed)


def polar(o,r,a):
    return o[0]+r*math.cos(a), o[1]+r*math.sin(a)


def mix(a,b,t):
    a=a.lstrip('#');b=b.lstrip('#')
    return tuple(round(int(a[j:j+2],16)*(1-t)+int(b[j:j+2],16)*t) for j in (0,2,4))


def pulse(i):
    return .35+.65*(.5-.5*math.cos(TAU*i/N))


def lamp(c,p,r,i,armed,col='#ffc465',dim='#594536'):
    c.disk(p,r+1.8,'#302c30','#bba892',.8)
    c.disk(p,r,mix(dim,col,pulse(i)) if armed else dim,INK,.7)
    if armed:
        c.disk((p[0]-.9,p[1]-1.2),r*.37,'#fff2c9',None)
    else:
        c.line([(p[0]-r*.5,p[1]-r*.35),(p[0],p[1]-r*.65)],'#9e8975',.7)


def stone_mask(i,armed):
    """A stylized side-profile stone beast; the open mouth points right."""
    c=Canvas((80,84),super_scale=3)
    c.poly([(5,7),(16,4),(34,7),(37,17),(33,67),(34,77),(13,80),(5,75)],'#72685a',INK,1.5)
    c.poly([(8,9),(16,6),(29,9),(26,17),(9,20)],'#b9af96',None)
    c.line([(10,31),(30,31),(29,53),(7,54)],'#544d46',1.5)
    c.line([(10,33),(27,33)],'#a99f86',.9)
    # One continuous carved head and crown, a deep mouth slit at the port.
    pts=[(19,24),(25,17),(25,9),(39,17),(47,18),(52,12),(61,24),
         (63,31),(74,36),(75,41),(61,43),(61,52),(74,51),(74,58),
         (62,66),(42,68),(25,61),(18,48)]
    c.poly(pts,'#948a72',INK,1.8)
    c.poly([(22,25),(27,19),(36,23),(46,22),(54,25),(62,34),(72,37),
            (60,39),(44,33),(30,36)],'#c4bba2',None)
    c.poly([(21,46),(31,48),(38,57),(51,60),(64,60),(73,54),(62,65),
            (42,67),(25,60)],'#665e52',None)
    c.poly([(58,41),(75,42),(75,51),(58,53),(49,48)],'#292b2d',INK,1)
    for x,y in ((62,42),(69,42),(67,52)):
        s=1 if y<48 else -1
        c.poly([(x-2,y),(x+2,y),(x,y+4*s)],'#d6cdb7','#665d50',.6)
    c.poly([(35,30),(49,27),(58,32),(46,35)],'#5b554c',INK,1)
    lamp(c,(48,31),3.1,i,armed,'#ffe2a1','#705a47')
    c.line([(36,38),(31,45),(37,52)],'#625c50',1.8)
    c.line([(39,39),(35,45),(40,51)],'#c0b69e',1.1)
    for x,y in ((12,12),(17,64),(41,62),(56,21)):
        c.line([(x,y),(x+3,y+4),(x+1,y+7)],'#5d574f',.85)
    if armed:
        c.line([(55,47),(71,47)],mix('#5f442c','#ffcf70',pulse(i)),2.5)
    return c.finish()


def bamboo_mask(i,armed):
    c=Canvas((80,84),super_scale=3)
    # Green split-bamboo panel and dark red lacquered face, not a metal gun.
    for j,x in enumerate((10,18,26,34)):
        c.box((x,42),5.1,34,'#718652',INK,1.1,r=3)
        c.line([(x-2,11),(x-2,73)],'#bcc78a',1.5)
        for y in (23+j%2*3,54+j%2*3):
            c.line([(x-4,y),(x+4,y)],'#435c40',2)
    for y in (14,69):
        c.box((22,y),16,3,'#70503e',INK,.8,r=1)
        for x in range(9,36,5):c.line([(x,y-2),(x+1,y+2)],'#d1ad71',.9)
    c.poly([(31,20),(27,6),(38,12),(43,20),(53,18),(61,6),(65,13),(65,27),(72,35),(75,42),
            (69,45),(72,53),(75,57),(65,65),(44,70),(29,62),(25,45)],'#a84a3e',INK,1.6)
    c.poly([(31,24),(44,22),(53,24),(64,29),(69,35),(56,33),(42,36),(30,32)],'#e18a64',None)
    c.poly([(28,7),(37,13),(40,19),(32,17)],'#e9d5a2','#704534',.7)
    c.poly([(54,19),(61,7),(64,14),(61,23)],'#e9d5a2','#704534',.7)
    c.poly([(32,49),(39,56),(53,60),(70,55),(64,64),(44,68),(31,61)],'#753a36',None)
    c.poly([(58,41),(75,42),(75,54),(58,53),(48,48)],'#2c2d2d',INK,1)
    c.poly([(60,40),(66,41),(63,46)],'#efe4bf',INK,.7)
    c.poly([(68,54),(73,54),(71,49)],'#efe4bf',INK,.7)
    c.line([(35,29),(47,26),(57,30)],'#532e32',3)
    lamp(c,(47,33),3.3,i,armed,'#f3df91','#524d30')
    curve(c,[(31,43),(37,45),(40,51),(34,55)],'#e5b77c',1.5)
    curve(c,[(37,43),(43,45),(45,51),(40,54)],'#713a36',1.4)
    c.line([(42,38),(47,41)],'#f5d296',1.3)
    if armed:c.line([(56,47),(72,48)],mix('#604f36','#f4d97a',pulse(i)),2.2)
    return c.finish()


def automaton(i,armed):
    c=Canvas((80,84),super_scale=3)
    c.poly([(5,10),(13,5),(38,5),(48,15),(48,69),(38,79),(13,79),(5,74)],'#54616b',INK,1.7)
    c.poly([(8,13),(14,8),(36,8),(43,16),(15,16),(15,70),(8,73)],'#97a6a6',None)
    for p in ((14,13),(14,71),(37,13),(37,71)):c.bolt(p,2.7,'#c4cfc6')
    c.poly([(18,27),(29,18),(51,18),(67,30),(75,35),(75,49),(67,54),(51,66),(29,66),(18,57)],'#364d54',INK,1.5)
    c.poly([(19,29),(30,21),(50,21),(66,32),(75,36),(58,37),(43,29),(29,29)],'#79aaa9',None)
    c.poly([(19,55),(30,63),(50,63),(66,52),(75,48),(58,47),(43,55),(29,55)],'#27383e',None)
    c.poly([(43,28),(57,35),(72,35),(72,49),(57,49),(43,56),(36,42)],'#1e3037',INK,1.1)
    # A geometric emitter crystal makes the opening visible from the side.
    v=mix('#345557','#9bf3e7',pulse(i)) if armed else '#456763'
    c.poly([(43,31),(58,34),(69,42),(58,50),(43,53),(37,42)],v,'#283c42',1.1)
    c.poly([(43,31),(58,34),(57,42),(37,42)],mix('#43615f','#d9fff1',pulse(i)) if armed else '#86a29b',None)
    c.poly([(37,42),(57,42),(58,50),(43,53)],'#396f69',None)
    c.line([(57,42),(72,42)],'#e5fff4' if armed else '#9bc3ba',2.4)
    for y in (24,60):lamp(c,(32,y),2.8,i,armed,'#b6ffe3','#395a55')
    return c.finish()


def noodle(i,armed):
    c=Canvas((80,84),super_scale=3)
    # Comic ravioli dispenser, polished brass and red enamel, pasta in its face.
    c.poly([(5,11),(15,5),(34,5),(43,13),(43,71),(34,79),(15,79),(5,73)],'#856244',INK,1.5)
    c.poly([(8,12),(16,8),(32,8),(38,14),(16,17),(16,68),(8,72)],'#d7ad70',None)
    for p in ((13,14),(13,70),(33,14),(33,70)):c.bolt(p,2.7,'#ebd18f')
    c.box((41,42),23,24,'#a84937',INK,1.6,r=9)
    c.poly([(19,30),(25,21),(51,21),(60,29),(62,35),(50,30),(27,30)],'#e17c54',None)
    c.box((45,42),14,15,'#c2954d',INK,1.2,r=4)
    c.box((49,42),11,11,'#4f3a32',INK,1.2,r=2)
    c.box((66,42),8.4,17,'#b18a51',INK,1.3,r=4)
    c.box((71,42),3.7,13.5,'#4c3c33',INK,1,r=2)
    for y in (28,56):c.line([(62,y),(70,y)],'#f6d98f',1.5)
    # Little fork insignia on the enamel housing.
    c.line([(30,38),(30,49)],'#ffe1a3',1.8)
    for x in (27,30,33):c.line([(x,34),(x,39)],'#ffe1a3',1.2)
    c.line([(27,39),(30,41),(33,39)],'#ffe1a3',1.2)
    lamp(c,(39,23),3.0,i,armed,'#ffe4a1','#694333')
    if armed:
        c.box((71,42),2.0,8,mix('#99723a','#ffe3a0',pulse(i)),None,r=1)
    return c.finish()


def cannon(i,armed,left=False):
    # Reuse the actual existing cannon artwork, without rebuilding its geometry.
    im=fort._draw_cannon('idle',0,1).convert('RGBA')
    w,h=fort.CANNON_FRAME; c=Canvas((w,h),super_scale=3)
    # Keep the mounted indicator present in both states.
    c.box((34,h-65),4.6,2.8,'#575052',INK,.9,r=1)
    lamp(c,(34,h-71),3.4,i,armed,'#ffcd75','#705041')
    im.alpha_composite(c.finish())
    return im.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if left else im


PLATES={
    'stone': ('#8c8170','#524e48','#c7bda4','#d5ab69'),
    'authority': ('#57646c','#303a44','#91a2ac','#eec05b'),
    'pasta': ('#d7a356','#956033','#f7db91','#c87c41'),
}


def plate(kind,pressed):
    c=Canvas((104,36),super_scale=3); mid,dark,light,accent=PLATES[kind]
    # Flat bottom; pressure cap moves 5 units, leaving the footprint constant.
    c.poly([(6,18),(14,14),(90,14),(98,18),(98,31),(6,31)],dark,INK,1.3)
    rect(c,9,26,95,30,mid)
    for x in (14,90):c.bolt((x,25),2.3,light)
    top=13 if pressed else 8
    if not pressed:
        for x in (20,84):
            c.box((x,18),4,5,dark,INK,.7,r=1)
            for y in (15,18,21):c.line([(x-3,y),(x+3,y)],light,.9)
    if kind=='pasta':
        # Wide raviolo with a pinched crimp all the way around its side profile.
        pts=[(10,top+7),(14,top+2),(90,top+2),(94,top+7),(90,top+13),(14,top+13)]
        c.poly(pts,mid,INK,1.2)
        c.box((52,top+6.5),34,5.6,'#e8b66a',None,r=4)
        c.line([(19,top+4),(85,top+4)],light,1.6)
        for x in range(15,91,5):c.line([(x,top+10),(x,top+13)],dark,.8)
        c.line([(21,top+11),(84,top+11)],'#b2763a',1)
    else:
        c.poly([(10,top+4),(16,top),(88,top),(94,top+4),(94,top+12),(10,top+12)],mid,INK,1.4)
        rect(c,16,top+1,88,top+4,light)
        rect(c,13,top+9,91,top+11,dark)
        if kind=='authority':
            for x in (22,37,52,67,82):
                c.poly([(x-7,top+5),(x+1,top+5),(x-3,top+9),(x-11,top+9)],accent,None)
        else:
            for x in (31,52,73):
                c.poly([(x-7,top+6),(x,top+3),(x+7,top+6),(x,top+9)],'#665e54',None)
                c.line([(x-5,top+6),(x,top+4),(x+5,top+6)],'#d8c9a6',.7)
            c.line([(18,top+8),(24,top+6),(26,top+7)],dark,.7)
    return c.finish()


def pod(kind,i,state):
    c=Canvas((72,44),super_scale=3)
    on=state!='off'; warn=state=='warning'; f=pulse(i) if warn else .68
    if kind=='rune':
        c.poly([(6,32),(13,25),(22,25),(25,17),(47,17),(50,25),(59,25),(66,32),(61,38),(11,38)],'#70635f',INK,1.5)
        c.poly([(10,32),(16,27),(56,27),(62,32),(59,35),(13,35)],'#c5ab83',None)
        for x in (16,28,44,56):
            c.line([(x-3,29),(x,26),(x+3,29)],'#59473e',1.2)
        c.oval((36,22),20,12,'#776e91',INK,1.5)
        c.oval((36,20),17,9,'#4c4666','#d0b7b2',1.2)
        color=mix('#655279','#ffe2ae' if warn else '#bca9f2',f) if on else '#77718b'
        c.poly([(36,5),(45,15),(43,25),(36,31),(29,25),(27,15)],color,INK,1.2)
        c.poly([(36,5),(36,21),(27,15)],('#ffe8bd' if warn else '#e3dcff') if on else '#ada7bb',None)
        c.poly([(36,21),(45,15),(43,25),(36,31)],('#a36754' if warn else '#77618c') if on else '#5f576d',None)
        if on:
            c.line([(20,25),(26,22),(26,28),(22,28)],color,1.4)
            c.line([(46,28),(50,23),(54,28)],color,1.4)
    else:
        c.poly([(5,31),(14,26),(19,25),(53,25),(58,26),(67,31),(64,38),(8,38)],'#34414a',INK,1.5)
        for x in (12,60):c.bolt((x,33),2.8,'#b7c6c6')
        c.poly([(15,28),(21,16),(27,12),(45,12),(51,16),(57,28),(51,33),(21,33)],'#637880',INK,1.5)
        c.poly([(17,27),(23,17),(28,14),(44,14),(49,17),(52,22),(29,21),(21,28)],'#a1b7b7',None)
        c.poly([(25,29),(47,29),(50,24),(22,24)],'#2f414b',None)
        c.box((36,17),12,6,'#364a50',INK,1.2,r=3)
        lamp(c,(36,16),5,i,on,'#ffb65a' if warn else '#a4f4c8','#53635a')
        for x in (24,48):
            rect(c,x-3,25,x+3,27,mix('#51615f','#f8d394',f) if on else '#43514e')
    return c.finish()


def beacon(kind,i,on):
    c=Canvas((40,52),super_scale=3)
    if kind=='industrial':
        c.box((20,43),15,5,'#46515b',INK,1.4,r=2)
        c.line([(8,40),(32,40)],'#9aa8a8',1.2)
        c.box((20,31),12,8,'#353c47',INK,1.4,r=3)
        c.box((20,22),11,14,'#69402f',INK,1.5,r=10)
        v=pulse(i) if on else 0
        c.box((20,22),8.7,11.6,mix('#7e4c30','#f5b54c',v),None,r=8)
        c.oval((20,24),5.7,7.4,mix('#a05c36','#ffe7a2',v),None)
        c.line([(15,14),(15,29)],mix('#bc855e','#fff2bf',v),1.9)
        for x in (12,20,28):c.line([(x,10 if x==20 else 15),(x,35)],'#503d35',1.2)
        c.line([(8,36),(32,36)],'#afa19a',1.6)
    else:
        c.poly([(5,43),(12,37),(15,32),(25,32),(28,37),(35,43),(31,48),(9,48)],'#73665b',INK,1.5)
        c.line([(9,42),(15,38),(25,38),(31,42)],'#c8b49a',1.1)
        v=pulse(i) if on else 0
        color=mix('#6e687d','#ffdda0',v)
        c.poly([(20,4),(30,17),(26,33),(20,39),(14,33),(10,17)],color,INK,1.3)
        c.poly([(20,4),(20,20),(10,17)],mix('#a4a2b3','#fff5dc',v),None)
        c.poly([(20,20),(30,17),(26,33),(20,39)],mix('#514c65','#a66b43',v),None)
        c.line([(14,22),(20,13),(26,22),(20,28),(14,22)],mix('#a8a5b5','#fff6cf',v),1.4)
    return c.finish()


def shot_ball(_):
    c=Canvas((48,48),super_scale=3);o=(24,24)
    c.disk(o,19,'#262c33',INK,1.4)
    # Stationary shading: round iron ball, not a rotating baked pose.
    for j in range(16,0,-1):
        t=1-j/16
        c.disk((24-6*t,24-7*t),j,mix('#3b444e','#abb7b8',t*t),None)
    c.oval((17.7,16.4),4.4,2.7,'#d6dfdc',None,angle=-32)
    return c.finish()


def shot_dart(_):
    # A deliberately stylized fantasy bamboo thorn, point in the +X direction.
    c=Canvas((72,24),super_scale=3)
    c.poly([(5,10),(49,10),(49,14),(5,14)],'#b9aa62',INK,.9)
    c.line([(8,10.5),(48,10.5)],'#f5e4a1',.9)
    for s in (-1,1):
        c.poly([(7,12),(9,12+s*7),(22,12+s*6),(26,12)],'#64836a',INK,.8)
        c.line([(11,12+s*4),(22,12+s*2)],'#c3cf92',.7)
    c.poly([(43,8),(53,9),(66,12),(53,15),(43,16),(47,12)],'#5f7779',INK,1)
    c.poly([(43,8),(53,9),(66,12),(47,12)],'#d3dfd8',None)
    return c.finish()


def shot_ravioli(_):
    c=Canvas((48,44),super_scale=3);o=(24,22)
    # Squared filled pasta, scalloped perimeter and a domed golden center.
    pts=[]
    corners=((6,5),(42,5),(42,39),(6,39))
    for k,a in enumerate(corners):
        b=corners[(k+1)%4];dx=b[0]-a[0];dy=b[1]-a[1];n=math.hypot(dx,dy)
        for j in range(18):
            t=j/18; off=1.5*(1 if j%2==0 else 0)
            pts.append((a[0]+dx*t+dy/n*off,a[1]+dy*t-dx/n*off))
    c.poly(pts,'#e2b15f','#895e34',1.25)
    for j in range(18,0,-1):
        t=1-j/18
        c.box((24-t*1.5,22-t*2.4),j*.76,j*.67,mix('#d5a052','#ffeab2',t*.95),None,r=j*.40)
    c.line([(13,11),(20,9),(28,10)],'#fff0be',1.4)
    for x in range(10,40,5):
        for y in (8,36): c.line([(x,y),(x,y+(2 if y==8 else -2))],'#b17d3e',.9)
    for y in range(10,35,5):
        c.line([(9,y),(11,y)],'#b17d3e',.8);c.line([(39,y),(37,y)],'#b17d3e',.8)
    return c.finish()


@dataclass(frozen=True)
class Part:
    size: tuple[int,int]
    draw: Callable[[int],Image.Image]
    frames: int=1
    anchors: tuple[tuple[str,tuple[float,float]], ...]=()
    directions: tuple[str,...]=('right',)
    projectile: bool=False


PARTS={}
for kind,fn in (('stone',stone_mask),('bamboo',bamboo_mask),('automaton',automaton),('noodle',noodle)):
    for state in ('idle','warning'):
        PARTS[f'launcher_{kind}_{state}']=Part((80,84),partial(fn,armed=state=='warning'),
            N if state=='warning' else 1,(('port',(75,48 if kind in ('stone','bamboo') else 42)),),tuple(ROT))
for kind in PLATES:
    for state in ('raised','pressed'):
        PARTS[f'plate_{kind}_{state}']=Part((104,36),lambda i,k=kind,s=state:plate(k,s=='pressed'),
            1,(('contact',(52,(13 if state=='pressed' else 8)+(2 if kind=='pasta' else 0))),('foot',(52,31))))
for kind in ('rune','automaton'):
    for state in ('off','armed','warning'):
        PARTS[f'pod_{kind}_{state}']=Part((72,44),
            lambda i,k=kind,s=state:pod(k,i,s),N if state=='warning' else 1,(('foot',(36,38)),))
for kind in ('industrial','rune'):
    for state in ('off','warning'):
        PARTS[f'beacon_{kind}_{state}']=Part((40,52),lambda i,k=kind,s=state:beacon(k,i,s=='warning'),N if state=='warning' else 1)
for state in ('idle','warning'):
    for face in ('right','left'):
        PARTS[f'cannon_{state}'+('' if face=='right' else '_left')]=Part(fort.CANNON_FRAME,
            partial(cannon,armed=state=='warning',left=face=='left'),N if state=='warning' else 1,
            (('port',(150 if face=='right' else 10,40)),('foot',(80,90))))
for kind,fn,size in (('ball',shot_ball,(48,48)),('dart',shot_dart,(72,24)),('ravioli',shot_ravioli,(48,44))):
    PARTS[f'shot_{kind}']=Part(size,fn,projectile=True)


def orient(p,size,direction):
    x,y=p;w,h=size
    return {'right':(x,y),'up':(y,w-x),'left':(w-x,h-y),'down':(h-y,x)}[direction]


@lru_cache(maxsize=192)
def image(part,i=0,direction='right'):
    spec=PARTS[part]; im=spec.draw(i%spec.frames)
    return im if ROT[direction] is None else im.transpose(ROT[direction])


def target(part,direction):
    spec=PARTS[part]; name='trap_'+part+('' if direction=='right' else '_'+direction)
    size=spec.size[::-1] if direction in ('up','down') else spec.size
    rows=[('idle',spec.frames,MS if spec.frames>1 else 400)]
    tags=['projectile','trap'] if spec.projectile else ['prop','scenery','trap']
    meta={'actor':{'character_id':name if spec.projectile else 'prop_'+name,'display_name':name.replace('_',' ').title()},
          'body':{'body_plan':'Prop','body_kind':'Scenery','traits':tags},'tags':tags}
    def frame(anim,i,n):return image(part,i,direction)
    def anchors(*_):
        w,h=spec.size
        pts={'center':(w/2,h/2),'origin':(w/2,h/2),**dict(spec.anchors)}
        return {'anchors':{k:{'x':float(x),'y':float(y)} for k,p in pts.items() for x,y in [orient(p,spec.size,direction)]}}
    def render(out_dir,**_):
        out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True)
        out=build_sheet(target=name,rows=rows,render_fn=frame,out_dir=out_dir,frame_size=size,
                        frame_meta_fn=anchors,auto_crop=False,trim=False,actor_metadata=meta)
        return [out[k] for k in ('canonical','canonical_transparent','spritesheet','yaml','ron','actor','preview')]
    def canonical(out_dir,**_):
        out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True)
        return write_canonical(name,rows,frame,out_dir,frame_size=size,auto_crop=False)
    return name,{'render':render,'render_canonical':canonical,'actor_metadata':meta}


TARGETS=dict(target(part,d) for part,p in PARTS.items() for d in p.directions)
