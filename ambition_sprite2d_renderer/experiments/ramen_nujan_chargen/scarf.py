"""His scarf, which is ramen: a nest of noodles round his neck, two tails of
crimped noodles, scallion rings, a carrot flower, and chopsticks through the
knot.

Each noodle is drawn on its own, dark broth round it, so the scarf reads as
noodles and not as striped cloth. A tail is a chain of short links hung from
the knot, and each link is three parts: its outline under every link, its
broth over every outline, and its noodles over all the broth, so a joint has
no line across it. The tails hang in the world and not on his body. ``tails``
gives each link the angle his original rows give it (``tail``, ``wave``,
``curl`` and ``long`` in ``targets/characters/ramen_nujan.py``), so one table
says where his scarf goes.
"""
import math

from ...authoring.rigdoc import RigDocument, sample_channel_spec
from ...chargen.drawkit import Part
from ...chargen.geometry import lerp
from ...chargen.legacy_vector import VectorKit
from ...chargen.svgout import SvgFragment
from ...targets.characters import ramen_nujan as old

#: A link's length in design units, and how many of his original links it spans.
LINK=10.5
SPAN=LINK/old.LINK
#: Each tail: its name, its links, its lead in the wave, its spread (degrees).
TAILS=(('a',4,0.,0.),('b',3,1.7,13.))
#: The knot from the base of his neck, in design units, for each view.
KNOTS={'front':(-3.,.5),'front_3q':(-7.4,1.6),'side':(-7.4,1.6),'back_3q':(-3.4,1.8),'back':(-2.6,1.8)}
#: The scarf's size against his original drawing, which stands 108 units high.
SIZE=.88
ROWS={name:n for name,n,_ms in old.ROWS}


def bone(tail,i):
    return f'scarf_{tail}{i}'


NOODLE=(255,217,112,255)
SHINE=(255,240,178,255)
BROTH=(150,88,36,255)
SCALLION=(98,176,74,255)
SCALLION_PALE=(214,240,160,255)
CARROT=(242,122,44,255)
LACQUER=(196,44,44,255)
#: Across a tail, the middle of each noodle, and how far it runs loose past
#: the last link.
STRANDS=((-3.75,15.),(-1.25,21.),(1.25,17.),(3.75,24.))
#: How far a noodle swings from its line. It is two waves to a link, so a noodle
#: runs through a joint without a break.
CRIMP=1.15
WIDE=1.95


def _noodle(k,d,points,width=WIDE,*,shine=True):
    """One noodle: dark broth round it, the noodle, and the light on it."""
    k.stroke(d,points,BROTH,width+.95)
    k.stroke(d,points,NOODLE,width)
    if shine:
        k.stroke(d,[(x-.32,y-.32) for x,y in points],SHINE,width*.36)


def _crimped(x,y0,y1,*,spread=0.,curl=0.):
    """A noodle down from ``y0``: ``spread`` leans it, ``curl`` hooks its end."""
    n=max(4,int(round((y1-y0)/.75)))
    out=[]
    for i in range(n+1):
        u=i/n; y=lerp(y0,y1,u)
        out.append((x+CRIMP*math.sin(2.*math.tau*y/LINK)+spread*u*u,y))
    if curl:
        (x,y),r=out[-1],2.1
        for i in range(1,8):
            t=i/7.*3.9
            out.append((x+curl*r*(1.-math.cos(t)),y+r*math.sin(t)))
    return out


def _wavy(points,amplitude=.85,waves=5.):
    """Points along a curve, crimped across it."""
    n=len(points); out=[]
    for i,(x,y) in enumerate(points):
        (ax,ay),(bx,by)=points[max(0,i-1)],points[min(n-1,i+1)]
        length=math.hypot(bx-ax,by-ay) or 1.
        a=amplitude*math.sin(math.tau*waves*i/(n-1))
        out.append((x-(by-ay)/length*a,y+(bx-ax)/length*a))
    return out


def _arc(x,y,rx,ry,a0,a1,n=40):
    return [(x+rx*math.cos(math.radians(lerp(a0,a1,i/n))),y+ry*math.sin(math.radians(lerp(a0,a1,i/n)))) for i in range(n+1)]


def _scallion(k,d,x,y,r=1.75):
    k.oval(d,(x,y),r+.55,r*.86+.55,old.OUTLINE)
    k.oval(d,(x,y),r,r*.86,SCALLION)
    k.oval(d,(x,y),r*.58,r*.48,SCALLION_PALE)


def _sticks(k,view):
    """Chopsticks through the knot, their thick ends up behind his shoulder."""
    kx,ky=KNOTS[view]
    lean=11.5 if view=='front' else 6.6 if view=='back' else 9.2
    def paint(d):
        for off,drop in ((0.,0.),(3.7,1.4)):
            a=(kx-lean+off,ky-17.+drop); b=(kx+5.+off*.35,ky+7.-drop)
            k.stroke(d,[a,b],old.OUTLINE,3.5)
            k.stroke(d,[a,b],LACQUER,2.1)
            k.stroke(d,[(a[0]-.4,a[1]),(b[0]-.4,b[1])],(238,110,96,255),.55)
            for u in (.08,.16):
                k.oval(d,(lerp(a[0],b[0],u),lerp(a[1],b[1],u)),1.05,.85,(255,214,120,255))
    return k.piece(('sticks',),paint)


def _roll(k,view):
    """A nest of noodles round his neck, with toppings."""
    axial=view in ('front','back'); rear=view.startswith('back')
    kx,ky=KNOTS[view]
    # Turns of noodle from the back of the nest to the front of it.
    w=10.4 if axial else 9.6
    turns=[_arc(0.,-1.6,w*.86,3.0,180.,360.),_arc(0.,-.6,w*.80,3.4,0.,180.),
           _arc(-.3,.6,w*.94,3.9,-14.,194.),_arc(.3,2.0,w*1.0,3.7,-10.,190.),
           _arc(-.2,3.6,w*1.02,3.4,-6.,186.),_arc(.2,5.0,w*.92,3.0,4.,176.)]
    def ground(d):
        k.oval(d,(0.,1.6),w+1.7,7.0,old.OUTLINE)
        k.oval(d,(0.,1.6),w+.7,6.0,BROTH)
    def nest(d):
        for i,turn in enumerate(turns):
            line=_wavy(turn,.62,5.5 if i%2 else 6.5)
            k.stroke(d,line,old.OUTLINE,WIDE+2.2) if i>=4 else None
        for i,turn in enumerate(turns):
            _noodle(k,d,_wavy(turn,.62,5.5 if i%2 else 6.5),WIDE)
        # Two loops have slipped out over his coat.
        for x,r in ((-4.6,2.6),(3.4,2.2)):
            loop=[(x-r,5.4),*_arc(x,7.6,r,3.4,180.,0.,14),(x+r,5.4)]
            k.stroke(d,loop,old.OUTLINE,WIDE+2.2)
            _noodle(k,d,loop)
    def flower(d):
        x,y=(4.6,1.2) if axial else (5.0,1.)
        ring=[(x+1.95*math.cos(math.radians(i*72.-90.)),y+1.95*math.sin(math.radians(i*72.-90.))) for i in range(5)]
        for p in ring:k.oval(d,p,2.1,2.1,old.OUTLINE)
        for p in ring:k.oval(d,p,1.5,1.5,CARROT)
        k.oval(d,(x,y),1.7,1.7,CARROT)
        k.oval(d,(x,y),.8,.8,(255,206,110,255))
    def toppings(d):
        for x,y in ((-1.8,.6),(-4.4,3.2),(1.2,4.4)) if not rear else ((3.6,.8),(5.8,3.4),(.8,4.6)):
            _scallion(k,d,x,y)
    def knot(d):
        k.oval(d,(kx,ky),4.6,4.2,old.OUTLINE)
        k.oval(d,(kx,ky),3.9,3.5,BROTH)
        for line in (_arc(kx,ky,2.9,2.5,-200.,120.),_arc(kx+.2,ky+.2,1.,.9,0.,330.)):
            _noodle(k,d,line,1.7)
    out=k.piece(('ground',),ground)
    if rear:
        out+=_sticks(k,view)
    out+=k.piece(('nest',),nest)
    if view!='front':
        out+=k.piece(('knot',),knot)
    out+=k.piece(('toppings',),toppings)
    return out+(k.piece(('flower',),flower) if not rear else '')


def scarf_art(ctx,zmap):
    view=ctx.view.key; f=ctx.fig; design=SIZE*f.H/108.
    k=VectorKit(f'scarf-{view}',ink=old.OUTLINE)
    nx,ny=ctx.p(f.joints['neck']); ny+=5.6*design
    # The front and the back are drawn for the unmirrored figure.
    flip=-1. if ctx.view.mirrored and view in ('front','back') else 1.
    def fragment(xml,x,y):
        sx,sy=ctx.cv.xy((x,y)); s=design*ctx.cv.unit
        return SvgFragment(xml,f'translate({sx:.6f} {sy:.6f}) scale({s*flip:.8f} {s:.8f})')
    parts=[Part('scarf_roll','torso',70.,[fragment(_roll(k,view),nx,ny)],'Scarf - nest',depth_layer='fixed')]
    if not view.startswith('back'):
        parts.append(Part('scarf_sticks','torso',45.,[fragment(_sticks(k,view),nx,ny)],'Scarf - chopsticks',depth_layer='fixed'))
    kx,ky=KNOTS[view]; kx=nx+kx*design*flip; ky=ny+ky*design
    # Behind him from the front; over his back from behind; else over the
    # coat and under the near arm and the head.
    z=min(zmap.values())-3. if view=='front' else 37. if not view.startswith('back') else 44.
    for t,(tail,links,_lead,_spread) in enumerate(TAILS):
        loose=[_crimped(x,0.,LINK+reach,spread=x*(.55 if i%2 else .25),curl=(-1. if x<0. else 1.))
               for i,(x,reach) in enumerate(STRANDS)]
        for i in range(links):
            last=i==links-1
            lines=loose if last else [_crimped(x,0.,LINK) for x,_reach in STRANDS]
            def edge(d):
                for line in lines:
                    k.stroke(d,line,old.OUTLINE,WIDE+2.5)
            def broth(d):
                for line in lines:
                    k.stroke(d,line,BROTH,WIDE+.95)
            def noodles(d):
                for line in lines:
                    k.stroke(d,line,NOODLE,WIDE)
                for line in lines:
                    k.stroke(d,[(x-.32,y) for x,y in line],SHINE,WIDE*.36)
                if i==links-2:
                    _scallion(k,d,-.6,2.6)
            y=ky+i*LINK*design
            hang=dict(attachment=('torso' if i==0 else bone(tail,i-1),(kx,y)),depth_layer='fixed')
            for name,dz,paint in (('edge',0.,edge),('broth',.1,broth),('noodles',.2,noodles)):
                parts.append(Part(f'{bone(tail,i)}_{name}',bone(tail,i),z+dz-.4*t,[fragment(k.piece((name,),paint),kx,y)],
                                  f'Scarf - tail {tail} {i}',**hang))
    return parts


def _row_hang(row,phase,loop):
    """Where the tails of his original ``row`` point at ``phase``."""
    n=ROWS[row]; x=phase*(n if loop else n-1); i=int(math.floor(x)); u=x-i
    at=(lambda j:j%n) if loop else (lambda j:min(j,n-1))
    a,b=(old.ROW_POSES[row](at(j),n) for j in (i,i+1))
    # On his back, his scarf lies along the floor past his head.
    a,b=(dict(p,tail=182.,curl=0.,wave=2.) if p['rot']==-90. else p for p in (a,b))
    hang={key:float(a[key])+(float(b[key])-float(a[key]))*u for key in ('tail','wave','curl','long')}
    # A thrown scarf stays inside the frame.
    return dict(hang,long=min(1.5,hang['long']))


def tails(compiled,doc,view,*,upright=()):
    """Add the tails' channels to compiled clips. Each ``(bone, parent)`` of
    ``upright`` is held level in the world by the same solve."""
    # The published rig poses by joint angles alone (``prepare_art``).
    fk=RigDocument({**doc,'ik_chains':[],'ik_legs':[]})
    rest,_=fk.solve('rest',0.)
    spec={b['name']:b for b in doc['bones']}
    names=[bone(t,i) for t,links,_l,_s in TAILS for i in range(links)]
    if names[0] not in spec:
        return compiled
    axial=view.key in ('front','back')
    # The floor for the middle of a tail, which is half a tail's width above it.
    floor=float(doc['frame']['ground_y'])-math.hypot(*spec[bone('a',1)]['offset'])*.5
    for name,clip in compiled.items():
        row=name if name in ROWS else 'talk' if name.startswith('front_talk') else 'idle'
        loop=clip['loop']; n=max(clip['frames'],2)
        if not loop and n<16:
            n=2*n-1
        times=[i/n for i in range(n)]+[1.] if loop else [i/(n-1) for i in range(n)]
        tracks={}
        for t in times:
            sampled={key:sample_channel_spec(track,t,loop) for key,track in clip['channels'].items()}
            world,_=fk.solve('rest',0.,sampled_channels=sampled)
            for b,parent in upright:
                tracks.setdefault(b,[]).append(rest[b].angle-world[parent].angle-float(spec[b].get('rest_angle',0.)))
            hang=_row_hang(row,t%1. if loop else t,loop)
            for tail,links,lead,spread in TAILS:
                parent=world['torso'].angle
                y=world[bone(tail,0)].origin[1]
                length=math.hypot(*spec[bone(tail,1)]['offset'])*hang['long']
                for i in range(links):
                    o=i*SPAN+.4
                    angle=(hang['tail']+spread+hang['curl']*o+hang['wave']*math.sin(math.tau*t-.85*o+lead)*(.35+.65*i/links))
                    if axial:
                        angle=90.+.25*(angle-90.)
                    # It lies along the floor where it would go through it.
                    # The loose ends run on past the last link.
                    run=length*(1. if i<links-1 else 2.5); room=floor-y
                    dip=math.sin(math.radians(angle))
                    if run*dip>room:
                        flat=math.degrees(math.asin(max(-1.,min(1.,room/run))))
                        angle=flat if math.cos(math.radians(angle))>0. else 180.-flat
                    y+=length*math.sin(math.radians(angle))
                    b=bone(tail,i)
                    here=rest[b].angle+angle-90.
                    tracks.setdefault(b,[]).append(here-parent-float(spec[b].get('rest_angle',0.)))
                    parent=here
                    tracks.setdefault(f'bone.{b}.scale_y',[]).append(hang['long'])
                    if i:
                        ox,oy=spec[b]['offset']
                        for axis,o in (('x',ox),('y',oy)):
                            tracks.setdefault(f'bone.{b}.{axis}',[]).append(o*(hang['long']-1.))
        for key,values in tracks.items():
            if max(values)-min(values)<1e-7:
                clip['channels'][key]={'const':values[0]}
            else:
                clip['channels'][key]={'keys':[[t,v,'linear'] for t,v in zip(times,values)]}
    return compiled
