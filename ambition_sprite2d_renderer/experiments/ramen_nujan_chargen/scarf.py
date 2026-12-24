"""His scarf, which is ramen: a loose nest of noodles round his neck, and
strands of them that flop behind him.

The noodles are soft. No two swing together: each strand is a chain of links
of its own, with two noodles that wander as they go, and each droops under its
own weight and follows late. ``tails`` starts each strand where his original
rows send his scarf (``tail``, ``wave``, ``curl`` and ``long`` in
``targets/characters/ramen_nujan.py``), and lets it bend from there. The
strands hang in the world, not on his body, and lie along the floor.

Each link is two parts, its outline under every link and its noodles over
every outline, so a joint has no line across it.
"""
import math

from ...authoring.rigdoc import RigDocument, sample_channel_spec
from ...chargen.drawkit import Part
from ...chargen.geometry import smoothstep
from ...chargen.legacy_vector import VectorKit
from ...chargen.svgout import SvgFragment
from ...targets.characters import ramen_nujan as old

#: A link's length in design units, and how many of his original links it spans.
LINK=8.
SPAN=LINK/old.LINK
#: Each strand: its name, its links, its lead in the wave, its spread
#: (degrees), and where it leaves the nest.
TAILS=(('a',5,0.,-7.,(-1.6,-.6)),('b',4,1.9,9.,(1.4,.8)),('c',5,3.7,22.,(-.2,2.2)))
#: The back of the nest from the base of his neck, in design units, by view.
KNOTS={'front':(-3.,.5),'front_3q':(-6.4,2.2),'side':(-6.4,2.2),'back_3q':(-2.4,2.4),'back':(-1.6,2.4)}
#: The scarf's size against his original drawing, which stands 108 units high.
SIZE=.9
ROWS={name:n for name,n,_ms in old.ROWS}

NOODLE=(255,219,122,255)
SHINE=(255,243,190,255)
BROTH=(158,96,40,255)
WIDE=2.5
#: The two noodles of each strand: where they lie across it, how far each
#: swings from there in each link (it passes its own line at every joint, and
#: the swings alternate, so it bends through a joint), and its loose end: how
#: far it runs on and which way it falls.
STRANDS={
    'a':((-1.5,(1.5,-1.0,1.9,-1.4,1.2),13.,-5.),(1.7,(-1.2,1.8,-1.0,1.6,-1.7),20.,3.5)),
    'b':((-1.6,(-1.6,1.1,-1.9,1.2),18.,-3.),(1.5,(1.3,-1.8,1.0,-1.5),11.,5.5)),
    'c':((-1.6,(1.0,-1.8,1.3,-1.1,1.8),10.,-6.),(1.5,(-1.7,1.1,-1.6,1.9,-1.0),16.,2.)),
}


def bone(tail,i):
    return f'scarf_{tail}{i}'


def _run(x,swing):
    """A noodle along one link."""
    return [(x+swing*math.sin(math.pi*i/10.),LINK*i/10.) for i in range(11)]


def _end(x,swing,reach,fall):
    """The last link of a noodle, and its limp end."""
    out=_run(x,swing)
    for i in range(1,17):
        u=i/16.
        out.append((x-swing*.9*math.sin(math.pi*reach*u/LINK)*(1.-.4*u)+fall*u**2.2,LINK+reach*u-abs(fall)*.35*u**4))
    return out


def _noodle(k,d,points,width=WIDE,*,joints=(0,0)):
    """One noodle: dark broth round it, the noodle, and the light on it. The
    broth stops short of its ``joints``, so it does not ring the next link."""
    k.stroke(d,points[joints[0]:len(points)-joints[1]],BROTH,width+.95)
    k.stroke(d,points,NOODLE,width)
    k.stroke(d,[(x-.45,y-.4) for x,y in points],SHINE,width*.3)


def _through(points,n=10):
    """A smooth curve through a few points (Catmull-Rom)."""
    p=[points[0],*points,points[-1]]; out=[]
    for a,b,c,e in zip(p,p[1:],p[2:],p[3:]):
        for i in range(n):
            t=i/n
            out.append(tuple(.5*(2*b[j]+(c[j]-a[j])*t+(2*a[j]-5*b[j]+4*c[j]-e[j])*t*t+(3*b[j]-a[j]-3*c[j]+e[j])*t**3) for j in (0,1)))
    return out+[points[-1]]


#: The noodles of the nest, back to front, on a nest one unit wide each way.
#: They sag and cross, and two of them have slipped down over his coat.
NEST=(((-.96,-.5),(-.5,-2.9),(.1,-3.6),(.6,-2.8),(.98,-.4)),
      ((-.9,-1.6),(-.45,.4),(.15,.9),(.6,.2),(.92,-1.4)),
      ((-1.0,.2),(-.6,2.4),(0.,1.9),(.5,2.8),(1.0,.4)),
      ((-.98,1.8),(-.5,2.2),(.1,4.2),(.62,3.4),(1.0,1.4)),
      ((-.92,3.2),(-.62,5.4),(-.1,5.0),(.4,6.2),(.94,3.0)),
      ((-.8,4.4),(-.66,8.6),(-.36,10.2),(-.12,7.8),(-.02,4.2)),
      ((.12,4.6),(.24,6.8),(.42,7.4),(.58,6.2),(.72,3.6)),
      ((-.98,2.4),(-.4,4.4),(.2,3.4),(.7,4.8),(.98,2.2)))


def _roll(k,view):
    axial=view in ('front','back')
    w=10.6 if axial else 9.8
    lines=[_through([(x*w,y) for x,y in turn]) for turn in NEST]
    def ground(d):
        for line in lines:
            k.stroke(d,line,old.OUTLINE,WIDE+2.5)
        k.oval(d,(0.,1.2),w*.9,4.2,BROTH)
    def nest(d):
        for line in lines:
            _noodle(k,d,line)
    return k.piece(('ground',),ground)+k.piece(('nest',),nest)


def scarf_art(ctx,zmap):
    view=ctx.view.key; f=ctx.fig; design=SIZE*f.H/108.
    k=VectorKit(f'scarf-{view}',ink=old.OUTLINE)
    nx,ny=ctx.p(f.joints['neck']); ny+=5.*design
    # The front and the back are drawn for the unmirrored figure.
    flip=-1. if ctx.view.mirrored and view in ('front','back') else 1.
    def fragment(xml,x,y):
        sx,sy=ctx.cv.xy((x,y)); s=design*ctx.cv.unit
        return SvgFragment(xml,f'translate({sx:.6f} {sy:.6f}) scale({s*flip:.8f} {s:.8f})')
    parts=[Part('scarf_roll','torso',70.,[fragment(_roll(k,view),nx,ny)],'Scarf - nest',depth_layer='fixed')]
    # Behind him from the front; over his back from behind; else over the
    # coat and under the near arm and the head.
    z=min(zmap.values())-3. if view=='front' else 37. if not view.startswith('back') else 44.
    for t,(tail,links,_lead,_spread,(ox,oy)) in enumerate(TAILS):
        kx=nx+(KNOTS[view][0]+ox)*design*flip; ky=ny+(KNOTS[view][1]+oy)*design
        for i in range(links):
            lines=[_end(x,swings[i],reach,fall) if i==links-1 else _run(x,swings[i]) for x,swings,reach,fall in STRANDS[tail]]
            def edge(d):
                for line in lines:
                    k.stroke(d,line,old.OUTLINE,WIDE+2.5)
                for line in lines:
                    k.stroke(d,line,BROTH,WIDE+.95)
            def noodles(d):
                for line in lines:
                    _noodle(k,d,line,joints=(3 if i else 0,0 if i==links-1 else 3))
            y=ky+i*LINK*design
            hang=dict(attachment=('torso' if i==0 else bone(tail,i-1),(kx,y)),depth_layer='fixed')
            for name,dz,paint in (('edge',0.,edge),('noodles',.1,noodles)):
                parts.append(Part(f'{bone(tail,i)}_{name}',bone(tail,i),z+dz-.3*t,[fragment(k.piece((name,),paint),kx,y)],
                                  f'Scarf - strand {tail} {i}',**hang))
    return parts


def _row_hang(row,phase,loop):
    """Where the scarf of his original ``row`` points at ``phase``."""
    n=ROWS[row]; x=phase*(n if loop else n-1); i=int(math.floor(x)); u=x-i
    at=(lambda j:j%n) if loop else (lambda j:min(j,n-1))
    a,b=(old.ROW_POSES[row](at(j),n) for j in (i,i+1))
    # On his back, his scarf lies along the floor past his head.
    a,b=(dict(p,tail=182.,curl=0.,wave=2.) if p['rot']==-90. else p for p in (a,b))
    hang={key:float(a[key])+(float(b[key])-float(a[key]))*u for key in ('tail','wave','curl','long')}
    # A thrown scarf stays inside the frame.
    return dict(hang,long=min(1.5,hang['long']))


def _bend(row,t,loop,lead,spread,links):
    """The world angle of each link of a strand: it leaves the nest where the
    row sends it, each link follows later than the one before, and its weight
    turns it down along its length. A thrown scarf is taut."""
    out=[]
    for i in range(links):
        o=i*SPAN+.4; along=(i+.5)/links
        late=t-.045*i-.012*lead
        hang=_row_hang(row,late%1. if loop else max(0.,late),loop)
        slack=max(0.,1.-max(0.,hang['long']-1.)*2.4)
        held=smoothstep(.35,.85,-math.sin(math.radians(hang['tail'])))
        angle=hang['tail']+spread*(.35+.65*slack)*(1.-.6*held)+hang['curl']*o
        angle+=(4.+1.5*hang['wave'])*slack*math.sin(math.tau*t-.95*o+lead)*(.3+.7*along)
        angle+=13.*slack*math.sin(1.7*o+lead*1.3)*along
        # Weight: the shorter way round to straight down (90 degrees). Where
        # the air holds a strand up, it only waves.
        down=(90.-angle+180.)%360.-180.
        out.append((angle+down*.62*slack*(1.-held)*along**1.25,hang['long']))
    return out


def tails(compiled,doc,view,*,upright=()):
    """Add the strands' channels to compiled clips. Each ``(bone, parent)`` of
    ``upright`` is held level in the world by the same solve."""
    # The published rig poses by joint angles alone (``prepare_art``).
    fk=RigDocument({**doc,'ik_chains':[],'ik_legs':[]})
    rest,_=fk.solve('rest',0.)
    spec={b['name']:b for b in doc['bones']}
    if bone('a',0) not in spec:
        return compiled
    axial=view.key in ('front','back')
    unit=math.hypot(*spec[bone('a',1)]['offset'])
    # The floor for the middle of a strand, which is half its width above it.
    floor=float(doc['frame']['ground_y'])-unit*.5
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
            for tail,links,lead,spread,_at in TAILS:
                parent=world['torso'].angle
                y=world[bone(tail,0)].origin[1]
                for i,(angle,long) in enumerate(_bend(row,t,loop,lead,spread,links)):
                    if axial:
                        angle=90.+.3*((angle-90.+180.)%360.-180.)
                    # It lies along the floor where it would go through it. The
                    # loose ends run on past the last link.
                    length=unit*long; run=length*(1. if i<links-1 else 3.); room=floor-y
                    if run*math.sin(math.radians(angle))>room:
                        flat=math.degrees(math.asin(max(-1.,min(1.,room/run))))
                        angle=flat if math.cos(math.radians(angle))>0. else 180.-flat
                    y+=length*math.sin(math.radians(angle))
                    b=bone(tail,i)
                    here=rest[b].angle+angle-90.
                    tracks.setdefault(b,[]).append(here-parent-float(spec[b].get('rest_angle',0.)))
                    parent=here
                    tracks.setdefault(f'bone.{b}.scale_y',[]).append(long)
                    if i:
                        ox,oy=spec[b]['offset']
                        for axis,o in (('x',ox),('y',oy)):
                            tracks.setdefault(f'bone.{b}.{axis}',[]).append(o*(long-1.))
        for key,values in tracks.items():
            if key in spec:
                # Neighbouring samples take the shorter way round.
                for i in range(1,len(values)):
                    values[i]=values[i-1]+(values[i]-values[i-1]+180.)%360.-180.
            if max(values)-min(values)<1e-7:
                clip['channels'][key]={'const':values[0]}
            else:
                clip['channels'][key]={'keys':[[t,v,'linear'] for t,v in zip(times,values)]}
    return compiled
