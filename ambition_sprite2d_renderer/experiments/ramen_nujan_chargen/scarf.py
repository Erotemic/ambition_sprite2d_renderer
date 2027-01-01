"""His scarf, which is ramen: noodles wound round his neck, and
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
#: (degrees), and where it leaves the wrap.
TAILS=(('a',5,0.,-7.,(-1.6,-.6)),('b',4,1.9,9.,(1.4,.8)),('c',5,3.7,22.,(-.2,2.2)))
#: The back of the wrap from the base of his neck, in design units, by view.
KNOTS={'front':(-3.,.5),'front_3q':(-6.4,2.2),'side':(-6.4,2.2),'back_3q':(-2.4,-6.),'back':(-1.6,-6.)}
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


def _noodle(k,d,points,width=WIDE,*,joints=(0,0),light=0):
    """One noodle: dark broth round it, the noodle, and the light on it. The
    broth stops short of its ``joints``, so it does not ring the next link, and
    the light stops ``light`` points short of each end."""
    k.stroke(d,points[joints[0]:len(points)-joints[1]],BROTH,width+.95)
    k.stroke(d,points,NOODLE,width)
    k.stroke(d,[(x-.45,y-.4) for x,y in points[light:len(points)-light]],SHINE,width*.3)


#: The noodles that go round his neck, top to bottom. Each is a closed turn:
#: its height, its radius, and how it wanders as it goes round (two waves, as
#: size, turns and lead), all in design units. The lower ones rest wider, on
#: his shoulders.
TURNS=((-2.6,7.7,(.8,2,.4),(.4,3,1.)),
       (-.2,9.0,(1.5,4,2.2),(.7,3,.3)),
       (1.5,9.7,(1.7,5,3.9),(.7,2,2.)),
       (3.0,10.3,(1.6,4,5.2),(.6,3,4.)))
#: How open the turns look from a little above, and how far the wrap leans
#: down to his throat from the nape of his neck (degrees), by view.
OPEN=3.1
LEAN={'front':0.,'front_3q':7.,'side':11.,'back_3q':6.,'back':0.}
#: Noodles that have slipped down over his coat, from turn to turn: the angle
#: round his neck where each starts and stops (90 is nearest the eye), and how
#: far it hangs.
SLIPS=((128.,84.,6.4),(82.,48.,3.6))
#: The depth of the turns that lie over his shoulders.
ON_SHOULDERS=70.
FAR=((205,148,70,255),(222,170,92,255))


def _turn(turn,start,stop,view):
    """A noodle round his neck from one angle to another. 0 is at the right,
    90 nearest the eye and 270 behind his neck."""
    height,radius,*waves=turn; lean=math.tan(math.radians(LEAN[view]))
    n=max(8,int(abs(stop-start)/6.)); out=[]
    for i in range(n+1):
        a=math.radians(start+(stop-start)*i/n)
        x=radius*math.cos(a); y=height+OPEN*math.sin(a)
        out.append((x,y+x*lean+sum(size*math.sin(turns*a+lead) for size,turns,lead in waves)))
    return out


def _slip(start,stop,hang,view):
    """A noodle that hangs in a loop from the lowest turn."""
    top=_turn(TURNS[-1],start,stop,view); n=len(top)-1
    return [(x,y+hang*math.sin(math.pi*i/n)**.7) for i,(x,y) in enumerate(top)]


def _wrap(k,view):
    """The wrap round his neck in three pieces: the half behind his neck, in
    the shade; the top turn before it, under his chin; and the lower turns,
    which lie over his shoulders. A noodle goes round from the near half to
    the far half with no end: its light fades into the shade past the corner."""
    far=[_turn(t,170.,370.,view) for t in TURNS]
    near=[_turn(t,-2.,182.,view) for t in TURNS]
    slips=[_slip(*slip,view) for slip in SLIPS]
    def shaded(d,line):
        k.stroke(d,line,FAR[0],WIDE)
        k.stroke(d,[(x,y-.4) for x,y in line],FAR[1],WIDE*.3)
    def behind(d):
        for line in far:
            k.stroke(d,line,old.OUTLINE,WIDE+2.5)
        for line in far:
            k.stroke(d,line,BROTH,WIDE+.95)
            shaded(d,line)
    def corners(d,turn):
        for i in range(18,0,-1):
            u=i/18.; colour=tuple(round(m+(n-m)*u) for m,n in zip(NOODLE,FAR[0]))
            for edge,way in ((-2.,-1.),(182.,1.)):
                k.stroke(d,_turn(turn,edge,edge+way*2.4*i,view),colour,WIDE)
    def before(turns,loops):
        def paint(d):
            for line in turns+loops:
                k.stroke(d,line,old.OUTLINE,WIDE+2.5)
            for line in turns:
                k.stroke(d,line,BROTH,WIDE+1.6)
            for line in loops:
                _noodle(k,d,line)
            for line in reversed(turns):
                corners(d,TURNS[near.index(line)])
                _noodle(k,d,line,joints=(1,1),light=3)
        return paint
    return (k.piece(('behind',),behind),k.piece(('under_chin',),before(near[:1],[])),
            k.piece(('on_shoulders',),before(near[1:],slips)))


def scarf_art(ctx,zmap):
    view=ctx.view.key; f=ctx.fig; design=SIZE*f.H/108.
    k=VectorKit(f'scarf-{view}',ink=old.OUTLINE)
    nx,ny=ctx.p(f.joints['neck']); ny+=5.*design
    # The front and the back are drawn for the unmirrored figure.
    flip=-1. if ctx.view.mirrored and view in ('front','back') else 1.
    def fragment(xml,x,y):
        sx,sy=ctx.cv.xy((x,y)); s=design*ctx.cv.unit
        return SvgFragment(xml,f'translate({sx:.6f} {sy:.6f}) scale({s*flip:.8f} {s:.8f})')
    # His neck comes up through the wrap, and his chin is over its top turn.
    parts=[Part(f'scarf_{name}','torso',at,[fragment(xml,nx,ny)],'Scarf - '+name.replace('_',' '),depth_layer='fixed')
           for name,at,xml in zip(('behind_neck','under_chin','on_shoulders'),(zmap['neck']-1.,49.,ON_SHOULDERS),_wrap(k,view))]
    # Behind him from the front; from behind, over the top turn, under the
    # others and down his back; else over the coat, under the near arm.
    z=min(zmap.values())-3. if view=='front' else 37. if not view.startswith('back') else 49.6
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
    """The world angle of each link of a strand: it leaves the wrap where the
    row sends it, each link follows later than the one before, and its weight
    turns it down along its length. A thrown scarf is taut."""
    out=[]
    for i in range(links):
        o=i*SPAN+.4; along=(i+.5)/links
        lag = .016 if row == "grab_dash" else .045
        late=t-lag*i-.012*lead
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


def _under_scarf(channels):
    """Keep his upper arms under the turns that lie on his shoulders. His
    forearms and hands can still cross them."""
    def cap(z):
        return min(float(z),ON_SHOULDERS-1.)
    for side in ('near','far'):
        track=channels.get(f'depth_group.{side}_arm_u.z')
        if track and 'const' in track:
            track['const']=cap(track['const'])
        elif track:
            track['keys']=[[key[0],cap(key[1]),*key[2:]] for key in track['keys']]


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
        _under_scarf(clip['channels'])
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
