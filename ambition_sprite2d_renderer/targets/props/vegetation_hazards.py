"""Botanical hazard art, with separate collision-relevant parts and state looks.

Foliage borrows the botanical blade geometry; the fungal anatomy and puffball
base use the existing incidental fungi painters. Use the existing
``generic_exotic_fx`` poison_cloud and spore_puff rows for emitted effects.
A warning loop never determines the timing of a bite or a spore release.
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
from ._botanical_art import curve, blade_outline
from . import incidental_fungi as fungi

INK = '#26392c'
TAU = math.tau
N = 12
MS = 90
ROT = {'right': None, 'up': Image.Transpose.ROTATE_90,
       'left': Image.Transpose.ROTATE_180, 'down': Image.Transpose.ROTATE_270}


def smooth(c, points, color, edge=INK, w=1.3):
    c.poly(catmull_rom_path(points, closed=True, steps=6), color, edge, w)


def line(c, points, color, w=1.2):
    c.line(catmull_rom_path(points, steps=6),color,w)


def mix(a,b,t):
    return tuple(round(int(a[j:j+2],16)*(1-t)+int(b[j:j+2],16)*t) for j in (1,3,5))


def pulse(i):
    return .5-.5*math.cos(TAU*i/N)


def leaf(c, root, bend, tip, width, color='#5d9348', light='#a8c979', dark='#395e3a'):
    # Use the same curved midrib and tapered outline as the existing grasses.
    pts=curve(root,bend,tip,24)
    l,r=blade_outline(pts,width)
    # blade_outline's first edge assumes a ground root. For side-growing leaves
    # close the little base on its actual stem instead.
    l[0]=r[0]=root
    c.poly(l+r[::-1],dark,INK,1)
    c.poly(l+list(pts)[::-1],color,None)
    c.line(pts[1:-2],light,.85)
    for k in (5,10,15):
        for edge in (l,r):
            c.line([pts[k],edge[k+3]],light,.48)


def stalk(c, points, widths, color='#63984c', light='#b6ce79', dark='#456d3b'):
    pts=catmull_rom_path(points,steps=9)
    # Interpolate half widths over the centerline; keep end caps rounded.
    ls,rs=[],[]
    for j,(x,y) in enumerate(pts):
        a,b=pts[max(0,j-1)],pts[min(len(pts)-1,j+1)]
        dx,dy=b[0]-a[0],b[1]-a[1]; norm=math.hypot(dx,dy) or 1
        f=j/(len(pts)-1)*(len(widths)-1); k=min(int(f),len(widths)-2)
        r=(widths[k]*(1-(f-k))+widths[k+1]*(f-k))*.5
        ls.append((x-dy/norm*r,y+dx/norm*r));rs.append((x+dy/norm*r,y-dx/norm*r))
    c.poly(ls+rs[::-1],color,INK,1.1)
    c.poly(ls+list(pts)[::-1],dark,None)
    c.line([((a[0]+p[0])*.5,(a[1]+p[1])*.5) for a,p in zip(rs,pts)],light,1.1)


SNAP_SIZE=(152,148)
HINGE=(59,66)
FOOT=(48,132)
JAW_SIZE=(98,56)
JAW_HINGE=(8,30)


@lru_cache(maxsize=1)
def snap_base():
    c=Canvas(SNAP_SIZE,super_scale=3)
    for bend,tip,w in (((24,120),(7,103),23),((32,107),(21,89),19),((82,128),(117,111),24),((63,113),(91,101),18)):
        leaf(c,FOOT,bend,tip,w)
    stalk(c,[FOOT,(41,111),(41,91),(50,75),HINGE],[20,15,12,12,15])
    # Folded stipules around the head's joint.
    smooth(c,[(44,81),(40,66),(46,59),(57,57),(66,64),(61,75)],'#759d4c',INK)
    line(c,[(44,76),(49,65),(55,61)],'#c7d28b',1.4)
    for b,t,w in (((38,96),(16,85),14),((60,106),(78,86),17)):
        leaf(c,(43,105),b,t,w)
    return c.finish()


def paint_jaw(c, origin, angle, lower=False, warning=0):
    """A single lobe, authored in hinge-local coordinates. Cilia follow its rim."""
    a=math.radians(angle);cs,sn=math.cos(a),math.sin(a)
    s=-1 if lower else 1
    def q(x,y):
        y*=s;return (origin[0]+cs*x-sn*y,origin[1]+sn*x+cs*y)
    def shape(pts,col,edge=None,w=1):smooth(c,[q(*p) for p in pts],col,edge,w)
    def stroke(pts,col,w=1):line(c,[q(*p) for p in pts],col,w)
    # The two lobes are broad leaf valves, not animal jaws.
    shape([(0,1),(10,-10),(30,-18),(55,-16),(73,-8),(79,-1),
           (70,5),(51,8),(26,7),(8,4)],'#629442',INK,1.4)
    shape([(6,-3),(23,-12),(42,-15),(60,-11),(72,-6),(54,-7),(30,-9),(13,-2)],'#a4c56a')
    shape([(6,0),(17,-5),(37,-7),(61,-5),(78,0),(66,5),(45,7),(21,6)],
          mix('#a34448','#e06c55',warning),'#64413a',.8)
    stroke([(8,1),(29,4),(52,5),(75,1)],'#e7a278',1.6)
    stroke([(7,-5),(23,-10),(44,-12),(63,-8),(74,-3)],'#c4d68d',1.15)
    for j in range(7):
        x=16+j*8.5
        stroke([(x-4,-10+2*math.sin(j*.8)),(x,-7),(x+4,-5)],'#486e37',.65)
    # Fine curled marginal teeth lean toward the tip; their lengths stagger.
    for j in range(10):
        x=12+j*6.5
        y=3.1+3.4*math.sin(math.pi*x/80)
        length=4.8+4.4*math.sin(math.pi*x/80)+.8*math.sin(j*2)
        c.poly([q(x-1.6,y-.9),q(x+1.9,y-.1),q(x+3,y+length*.65),
                q(x+1.3,y+length),q(x-.6,y+length*.62)],'#d8dfa0','#45633b',.65)
        c.line([q(x-.5,y+.7),q(x+1.3,y+length*.8)],'#f1e8b5',.62)
    # Soft hinge bulge on each leaf.
    shape([(-3,1),(1,-5),(8,-4),(12,0),(8,4),(1,5)],'#769f48','#3e6238',.8)


def snap_jaw(lower=False):
    c=Canvas(JAW_SIZE,super_scale=3)
    # Local origin is chosen separately for each orientation so the entire
    # rigid leaf fits; both publish the exact hinge in their own frame.
    paint_jaw(c,(8,24) if lower else JAW_HINGE,0,lower)
    return c.finish()


def snap_pose(state,i=0):
    # Collision-sensitive angles are fixed per published look. Only the warning
    # color changes inside a loop. Intermediate angles in preview are not a
    # damage schedule.
    angles={'open':(-37,35),'warning':(-45,41),'closed':(-3,3)}
    u,l=angles[state]
    return snap_assembled(u,l,pulse(i) if state=='warning' else 0)


def snap_assembled(u,l,warning=0):
    im=snap_base().copy();c=Canvas(SNAP_SIZE,super_scale=3)
    paint_jaw(c,HINGE,l,True,warning)
    paint_jaw(c,HINGE,u,False,warning)
    im.alpha_composite(c.finish());return im


PITCHER_SIZE=(112,144)
PITCHER_MOUTH=(57,42)
PITCHER_FOOT=(54,124)


def pitcher(i,warning=False):
    c=Canvas(PITCHER_SIZE,super_scale=3)
    for bend,tip,w in (((22,114),(7,96),24),((76,117),(104,101),21),((32,93),(21,74),18),((86,89),(99,72),16)):
        leaf(c,PITCHER_FOOT,bend,tip,w,'#618d45','#adc778','#415f3d')
    stalk(c,[(52,124),(50,109),(56,99)],[19,15,12])
    # A bulging pitcher tapers into the root and has a pronounced rolled lip.
    smooth(c,[(27,42),(32,55),(29,72),(33,91),(45,108),(61,111),
              (77,101),(83,83),(82,63),(87,42)],'#b48342','#504334',1.6)
    smooth(c,[(32,48),(37,60),(34,77),(41,95),(54,104),(54,77),(53,57)],'#d6a653',None)
    smooth(c,[(58,49),(75,46),(75,72),(76,83),(70,99),(60,106),(64,83)],'#79513e',None)
    # Red mottling follows the shape rather than looking like surface buttons.
    for x,y,r in ((41,59,2.8),(61,62,3.3),(49,76,3.5),(70,78,2.9),(43,90,2.7),(57,94,3.1),(77,65,2)):
        c.oval((x,y),r,r*1.8,'#965247',None,angle=-12)
        c.line([(x-r*.5,y-r*.8),(x,y-r*.35)],'#c0824a',.65)
    line(c,[(34,54),(38,69),(38,83),(46,96)],'#f0c779',1.7)
    # Dark inner chamber and visible acidic nectar. Deliberately shallow top
    # opening: it does not imply the outer cup is a damage box.
    c.oval(PITCHER_MOUTH,31,12,'#d89762','#563b32',1.5)
    c.oval((57,42),24,7.9,'#4d4332','#904e38',1)
    c.oval((57,44),20.4,5.2,mix('#72852f','#c9df64',pulse(i)*(.8 if warning else .22)),None)
    for j in range(5):
        x=43+j*6.8;y=43+1.7*math.sin(j+i*TAU/N)
        c.oval((x,y),1.6+.4*math.sin(j),.9,'#d4e88d',None)
    line(c,[(29,40),(35,46),(48,51),(65,51),(84,43)],'#f1bb7f',2.6)
    # The pitcher lid is held open, attached behind the lip by a curved petiole.
    stalk(c,[(76,37),(81,26),(76,19)],[8,5,5],'#87974d','#d5d69a')
    leaf(c,(78,24),(59,10),(32,16),25,'#a1b45a','#d8df90','#647a46')
    line(c,[(71,22),(58,17),(43,16)],'#e3d99a',1.1)
    return c.finish()


RUNNER_SIZE=(192,64)
RUNNER_ROOT=(9,28)
RUNNER_TIP=(165,28)


def thorn_runner(i,retracted=False):
    c=Canvas(RUNNER_SIZE,super_scale=3,transform=lambda p:(p[0]+8,p[1]+4))
    # Both states share the same root socket. The extended silhouette is
    # deliberately narrow; no collision is implied for foliage at the root.
    if retracted:
        pts=[RUNNER_ROOT,(18,20),(32,12),(48,17),(51,31),(40,40),(29,33),(33,25),(42,24)]
    else:
        pts=[RUNNER_ROOT,(34,23),(57,30),(83,23),(111,31),(137,24),RUNNER_TIP]
    stalk(c,pts,[15,13,12,10,8,6],'#806449','#c2a373','#5c4836')
    if retracted:
        for j,(x,y,side) in enumerate(((18,18,-1),(32,13,-1),(49,18,-1),(51,32,1),(39,41,1))):
            c.poly([(x-3,y),(x+3,y),(x+2,y+side*(5+2*pulse(i)))],'#a6784a',INK,.8)
        for root,bend,tip,w in (((18,24),(11,10),(9,5),12),((16,32),(12,43),(6,49),12)):
            leaf(c,root,bend,tip,w)
    else:
        centers=catmull_rom_path(pts,steps=12)
        for j,k in enumerate(range(5,len(centers)-4,4)):
            x,y=centers[k]; a,b=centers[k-1],centers[k+1]
            dx,dy=b[0]-a[0],b[1]-a[1];L=math.hypot(dx,dy);ux,uy=dx/L,dy/L;nx,ny=-uy,ux
            s=-1 if j%2==0 else 1
            length=8+4.5*(.5+.5*math.sin(j*2.7))
            width=3+1.1*math.sin(j*1.7+.6)
            rad=6-2*k/len(centers)
            def q(t,r):return (x+ux*t+nx*s*(rad+r),y+uy*t+ny*s*(rad+r))
            # The hooks are swept backward, with a narrow recurved point.
            smooth(c,[q(-width,-1),q(-width*.7,length*.45),q(-width*1.7,length),
                      q(-width*.7,length*.92),q(width*.65,length*.40),q(width,-1)],'#ad8856','#574635',.8)
            line(c,[q(-width*.8,.2),q(-width*.85,length*.5),q(-width*1.55,length*.86)],'#e3c692',.8)
            # A few small attached leaflets, not a continuous green blade.
            if j in (3,8,13):
                r=q(1,-1);tip=q(9,6);bend=q(4,8)
                leaf(c,r,bend,tip,6,'#72964b','#b7cc83','#456737')
        leaf(c,(14,27),(12,12),(5,7),10)
        leaf(c,(14,30),(13,43),(5,48),11)
    return c.finish()


SPORE_SIZE=(116,112)
SPORE_FOOT=(58,104)
SPORE_PORT=(57,26)
# Shared fungal anatomy with a palette authored for toxic warning cues.
TOXIC=fungi.Palette('#7863a3','#b89bd6','#4f426f','#c0cba3','#ebefc4','#70866c','#3e364e','glow')


@lru_cache(maxsize=1)
def spore_base():
    im=Image.new('RGBA',SPORE_SIZE)
    specs=(fungi.Mushroom(30,103,30,17,-8),fungi.Mushroom(83,104,32,18,8),
           fungi.Mushroom(58,104,60,40,-1))
    for layer in fungi.cluster(SPORE_SIZE,specs,TOXIC,881):im.alpha_composite(layer)
    return im


def spore(i,warning=False):
    im=spore_base().copy();c=Canvas(SPORE_SIZE,super_scale=3)
    # Distinct swollen vents above the cap. Existing poison/spore VFX are
    # spawned separately at the primary emitter when gameplay requests them.
    for j,(x,y,r) in enumerate(((32,33,5.3),(57,26,9),(82,34,5.5))):
        v=pulse(i) if warning else 0
        # Raised fleshy pores blend into the cap rather than reading as metal fittings.
        def q(u,z):return (x+u*r,y+z*r)
        smooth(c,[q(-1.1,.12),q(-.94,-.42),q(-.35,-.72),q(.18,-.66),q(.78,-.44),
                  q(1.05,.12),q(.72,.48),q(-.05,.61),q(-.76,.44)],'#987eb6','#514260',.8)
        smooth(c,[q(-.72,.05),q(-.50,-.28),q(-.10,-.40),q(.34,-.32),q(.67,-.04),
                  q(.39,.26),q(-.06,.30),q(-.55,.23)],'#394537',None)
        c.oval((x,y+.5),r*.43,r*.18,mix('#70874c','#d8f6a1',v*.95),None)
        line(c,[q(-.86,-.16),q(-.44,-.47),q(.03,-.50),q(.64,-.30)],'#dac3e7',.8)
        for u in (-.85,.82):line(c,[q(u,.37),q(u*1.12,.58)],'#665277',.7)
    if warning:
        for x,y in ((39,41),(72,42),(49,38),(65,34)):
            c.disk((x,y),1.25+v*.5,mix('#b0b398','#e0f8a9',v),None)
    im.alpha_composite(c.finish());return im


# Existing puffball cluster reused without changing its original ordinary form.
PUFF_SIZE=(94,66)
PUFF_PORT=(45,11)


@lru_cache(maxsize=1)
def puff_base():return fungi.ART['incidental_puffballs'].assemble()


def puff_warning(i):
    im=puff_base().copy();c=Canvas(PUFF_SIZE,super_scale=3)
    for x,y,r in ((45,11,5.3),(72,31,3.7),(23,34,3.0)):
        v=pulse(i)
        c.oval((x,y),r+1,r*.72,'#aa8860','#65513d',.85)
        c.oval((x,y+.4),r*.72,r*.43,mix('#6d573e','#e4b96d',v),None)
        c.line([(x-r*.72,y-.2),(x,y-r*.53),(x+r*.7,y-.2)],'#e9d5aa',.85)
    im.alpha_composite(c.finish());return im


@dataclass(frozen=True)
class Part:
    size: tuple[int,int]
    draw: Callable[[int],Image.Image]
    frames: int=1
    anchors: tuple[tuple[str,tuple[float,float]], ...]=()
    directions: tuple[str,...]=('right',)
    mirror: bool=False


PARTS={
    'snap_base':Part(SNAP_SIZE,lambda i:snap_base(),anchors=(('root',FOOT),('foot',(48,141)),('hinge',HINGE)),directions=('right','left'),mirror=True),
    'snap_upper':Part(JAW_SIZE,lambda i:snap_jaw(),anchors=(('hinge',JAW_HINGE),('tip',(87,30))),directions=('right','left'),mirror=True),
    'snap_lower':Part(JAW_SIZE,lambda i:snap_jaw(True),anchors=(('hinge',(8,24)),('tip',(87,24))),directions=('right','left'),mirror=True),
    'pitcher':Part(PITCHER_SIZE,pitcher,N,(('root',PITCHER_FOOT),('foot',(54,133)),('mouth',PITCHER_MOUTH))),
    'pitcher_warning':Part(PITCHER_SIZE,partial(pitcher,warning=True),N,(('root',PITCHER_FOOT),('foot',(54,133)),('mouth',PITCHER_MOUTH))),
    'thorn_runner_extended':Part(RUNNER_SIZE,thorn_runner,1,(('root',(17,32)),('tip',(173,32))),tuple(ROT)),
    'thorn_runner_retracted':Part(RUNNER_SIZE,partial(thorn_runner,retracted=True),N,(('root',(17,32)),),tuple(ROT)),
    'spore_mushroom':Part(SPORE_SIZE,spore,1,(('root',SPORE_FOOT),('emitter',SPORE_PORT))),
    'spore_mushroom_warning':Part(SPORE_SIZE,partial(spore,warning=True),N,(('root',SPORE_FOOT),('emitter',SPORE_PORT))),
    'puffball_warning':Part(PUFF_SIZE,puff_warning,N,(('emitter',PUFF_PORT),('root',(45,62)))),
}
for state in ('open','warning','closed'):
    PARTS['snap_'+state]=Part(SNAP_SIZE,partial(snap_pose,state),N if state=='warning' else 1,
                             (('root',FOOT),('foot',(48,141)),('hinge',HINGE)),('right','left'),True)


def orient(p,spec,direction):
    x,y=p;w,h=spec.size
    if spec.mirror and direction=='left':return (w-x,y)
    return {'right':(x,y),'up':(y,w-x),'left':(w-x,h-y),'down':(h-y,x)}[direction]


@lru_cache(maxsize=128)
def image(part,i=0,direction='right'):
    spec=PARTS[part];im=spec.draw(i%spec.frames)
    if spec.mirror and direction=='left':return im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    return im if ROT[direction] is None else im.transpose(ROT[direction])


def target(part,direction):
    spec=PARTS[part];name='vegetation_'+part+('' if direction=='right' else '_'+direction)
    size=spec.size[::-1] if direction in ('up','down') else spec.size
    rows=[('idle',spec.frames,MS if spec.frames>1 else 400)]
    tags=['prop','scenery','vegetation','hazard']
    meta={'actor':{'character_id':'prop_'+name,'display_name':name.replace('_',' ').title()},
          'body':{'body_plan':'Prop','body_kind':'Scenery','traits':tags},'tags':tags}
    def frame(anim,i,n):return image(part,i,direction)
    def anchors(*_):
        w,h=spec.size
        pts={'center':(w/2,h/2),'origin':(w/2,h/2),**dict(spec.anchors)}
        return {'anchors':{k:{'x':float(x),'y':float(y)} for k,p in pts.items() for x,y in [orient(p,spec,direction)]}}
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
