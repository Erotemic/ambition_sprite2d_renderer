"""His mathematics, written in chalk-gold: which symbol, where, and when.

The symbols are the painters of his original drawing, painted as vectors. A
symbol hangs from a joint of his and stays upright in the world, so a sigma at
his hand does not turn over when his hand does. ``CUES`` says when each row
shows each symbol, in parts of the row; the windows cover the part of the row
where the move of that name (``movesets/ramen_nujan.ron``) can strike.
"""
import math

from ...chargen.draw import grip_point
from ...chargen.drawkit import Part
from ...chargen.legacy_vector import VectorKit
from ...chargen.svgout import SvgFragment
from ...targets.characters import ramen_nujan as old


class ChalkKit(VectorKit):
    """The vector kit, with outlined chalk made of strokes as well as shapes."""

    _marks=None

    def star4(self,d,c,r,fill,outline=old.OUTLINE,width=.9,waist=.34):
        self.poly(d,[(c[0]+math.cos(math.radians(i*45.-90.))*(r if i%2==0 else r*waist),
                      c[1]+math.sin(math.radians(i*45.-90.))*(r if i%2==0 else r*waist)) for i in range(8)],fill,outline,width)

    def tick(self,d,c,r,fill,width):
        self.stroke(d,[(c[0]-r,c[1]),(c[0]-.3*r,c[1]+.7*r),(c[0]+r,c[1]-.8*r)],fill,width)

    def stroke(self,d,pts,fill,width):
        if self._marks is None:
            VectorKit.stroke(d,pts,fill,width)
        else:
            self._marks.append(('stroke',list(pts),width))

    def poly(self,d,pts,fill,outline=None,width=1.):
        if self._marks is None:
            VectorKit.poly(d,pts,fill,outline,width)
        else:
            self._marks.append(('poly',list(pts),0.))

    def oval(self,d,c,rx,ry,fill,outline=None,width=1.):
        if self._marks is None:
            VectorKit.oval(d,c,rx,ry,fill,outline,width)
        else:
            ring=[(c[0]+rx*math.cos(math.tau*i/40.),c[1]+ry*math.sin(math.tau*i/40.)) for i in range(41)]
            self._marks.append(('stroke',ring,width) if fill is None else ('poly',ring[:-1],0.))

    def solid(self,key,shape,fill,detail=None,**kw):
        if key[0]!='chalk':
            return super().solid(key,shape,fill,detail,**kw)
        self._marks=[]
        shape(None)
        marks,self._marks=self._marks,None
        dark,edge=kw['shade_colour'],kw['outline']
        def paint(d):
            for colour,grow,shift in ((old.OUTLINE,edge,0.),(dark,0.,0.),(fill,-.28,-.22)):
                for kind,pts,width in marks:
                    pts=[(x-shift*.6,y+shift) for x,y in pts]
                    if kind=='stroke':
                        VectorKit.stroke(d,pts,colour,max(.5,width+2.*grow))
                    else:
                        VectorKit.poly(d,pts,colour,colour if grow>0. else None,2.*grow)
        return self.piece(key,paint)


def at(k,xml,x,y,turn=0.):
    return f'<g transform="translate({x:.3f} {y:.3f}) rotate({turn:.3f})">{xml}</g>' if xml else ''


def _burst_bang(size,bang):
    return lambda k:old._burst(size,K=k)+old._bang(bang,K=k)


def _seal(radius):
    return lambda k:''.join(old._seal(radius,K=k))


def _sparkles(*points):
    return lambda k:''.join(at(k,old._sparkle(r,K=k),x,y) for x,y,r in points)


def _sweep(radius,tail,lead,width,symbol):
    """An arc from ``tail`` to ``lead`` degrees, with a symbol at its head."""
    sign=1. if lead>tail else -1.
    tip=math.radians(lead+sign*13.)
    return lambda k:old._swoosh(radius,tail,lead,width,K=k)+at(k,symbol(k),(radius+3.)*math.cos(tip),(radius+3.)*math.sin(tip))


def _orbit(phase):
    def paint(k):
        out=''
        for i,part in enumerate((old._sigma(5.,K=k),old._bang(5.5,K=k),old._infinity(6.5,K=k))):
            a=math.tau*(phase/8.+i/3.)
            out+=at(k,part,34.*math.cos(a),13.*math.sin(a))
        return out
    return paint


def _dream(k):
    # The cloud stays under the top of the figure's drawing cell.
    return at(k,old._puff(2.,K=k),-14.,-15.)+at(k,old._puff(3.2,K=k),-20.,-21.)+at(k,old._bubble(1.12,K=k),-28.,-35.)


def _stream(reach,grow):
    return lambda k:(at(k,old._noodle(reach,K=k),0.,0.,-5.)+at(k,old._sigma(7.+3.*grow,K=k),reach+11.,-4.-3.*grow)
                     +at(k,old._partition(K=k),4.+12.*grow,8.+4.*grow))


SIGMA=lambda k:old._sigma(6.5,K=k)
TICK=lambda k:old._tick(4.5,K=k)
#: name: (joint, offset in the design units of his original drawing, painter)
SYMBOLS={
    'sigma_near':('near',(15.,-2.),lambda k:old._sigma(5.,K=k)+at(k,old._sparkle(3.,K=k),9.,-8.)),
    'infinity_far':('far',(16.,-2.),lambda k:old._infinity(7.,K=k)+at(k,old._sparkle(3.,K=k),9.,-8.)),
    'bang_near_1':('near',(16.,-1.),_burst_bang(10.,6.5)),
    'bang_near_2':('near',(18.,-1.),_burst_bang(13.,8.)),
    'bang_side_1':('near',(18.,0.),_burst_bang(12.,8.5)),
    'bang_side_2':('near',(22.,0.),lambda k:_burst_bang(16.,10.5)(k)+at(k,old._sigma(4.5,K=k),-5.,20.)),
    'slash_1':('chest',(0.,0.),_sweep(46.,-150,-80,8.,SIGMA)),
    'slash_2':('chest',(0.,0.),_sweep(47.,-120,-20,10.,SIGMA)),
    'slash_3':('chest',(0.,0.),_sweep(47.,-60,45,10.,SIGMA)),
    'tilt_up_1':('chest',(0.,0.),_sweep(45.,20,-50,8.,TICK)),
    'tilt_up_2':('chest',(0.,0.),_sweep(45.,-20,-118,8.,TICK)),
    'low_sweep':('near',(8.,2.),lambda k:old._swoosh(14.,-70,70,5.5,K=k)),
    'up_1':('near',(2.,-20.),lambda k:old._bang(7.5,K=k)+at(k,old._swoosh(11.,200,340,4.,K=k),0.,10.)),
    'up_2':('near',(2.,-30.),lambda k:old._bang(8.5,K=k)+at(k,old._swoosh(12.,200,340,4.5,K=k),0.,11.)+_sparkles((-12.,6.,3.),(13.,-2.,3.))(k)),
    'seal_ground':('near',(9.,0.),lambda k:_seal(11.)(k)+_sparkles((-15.,-12.,3.),(16.,-14.,3.))(k)),
    'seal_feet':('hip',(1.,40.),_seal(9.)),
    'seal_palm':('near',(16.,-2.),_seal(10.5)),
    'kick_front':('foot',(4.,0.),lambda k:old._swoosh(14.,-70,70,5.5,K=k)+at(k,old._sparkle(3.5,K=k),19.,-7.)),
    'kick_back':('foot',(-11.,0.),_burst_bang(9.,5.5)),
    'dash_burst':('near',(13.,2.),lambda k:old._burst(10.,K=k)+old._sigma(5.,K=k)),
    'tick_near':('near',(14.,-6.),lambda k:old._tick(4.5,K=k)),
    'bracket':('hip',(40.,-26.),lambda k:old._bracket(20.,K=k)),
    'bracket_tick':('hip',(31.,-54.),lambda k:old._tick(5.,K=k)),
    'dream':('head',(0.,0.),_dream),
    'stars_a':('head',(0.,0.),_sparkles((16.,-26.,4.),(-46.,-26.,2.5),(25.,-6.,3.))),
    'stars_b':('head',(0.,0.),_sparkles((16.,-26.,2.5),(-46.,-26.,4.),(25.,-6.,2.))),
    'dizzy_a':('head',(0.,-19.),_sparkles((-15.,0.,4.),(6.,3.5,3.),(9.,-3.5,3.))),
    'dizzy_b':('head',(0.,-19.),_sparkles((-6.,3.5,3.),(15.,0.,4.),(-9.,-3.5,3.))),
    'series':('hip',(-4.,41.),lambda k:old._partition(K=k)),
    'series_head':('near',(1.,-14.),lambda k:old._sigma(6.,K=k)),
    'stream_1':('near',(8.,0.),_stream(10,.3)),
    'stream_2':('near',(8.,0.),_stream(22,1.)),
    **{f'orbit_{i}':('hip',(0.,-17.),_orbit(i)) for i in range(4)},
}


def _loop(*names,times=1):
    n=len(names)*times
    return tuple((names[i%len(names)],i/n,(i+1)/n) for i in range(n))


#: row: (symbol, from, to), in parts of the row.
CUES={
    'jab':(('sigma_near',.18,.66),),
    'jab_2':(('infinity_far',.18,.66),),
    'punch':(('bang_near_1',.36,.55),('bang_near_2',.55,.80)),
    'slash':(('slash_1',.28,.40),('slash_2',.40,.54),('slash_3',.54,.76)),
    'tilt_up':(('tilt_up_1',.30,.46),('tilt_up_2',.46,.76)),
    'tilt_down':(('low_sweep',.40,.76),),
    'attack_side':(('bang_side_1',.36,.50),('bang_side_2',.50,.78)),
    'attack_up':(('up_1',.38,.52),('up_2',.52,.78)),
    'air_up':(('up_1',.34,.50),('up_2',.50,.76)),
    'attack_down':(('seal_ground',.46,.88),),
    'air_down':(('seal_feet',.26,.80),),
    'air_neutral':_loop('orbit_0','orbit_1','orbit_2','orbit_3',times=2)[1:7],
    'air_forward':(('kick_front',.28,.68),),
    'air_back':(('kick_back',.28,.68),),
    'dash_attack':(('dash_burst',.26,.68),),
    'special_up':(('series',.16,1.1),('series_head',.16,.80)),
    'special_down':(('seal_palm',.14,.84),),
    'pummel':(('tick_near',.40,.80),),
    'throw_forward':(('bang_near_2',.44,.78),),
    'parry':(('bracket',.0,1.1),('bracket_tick',.25,.80)),
    'shield_hit':(('bracket',.0,1.1),),
    'block':(('bracket',.0,1.1),),
    'interact':(('tick_near',.40,.76),),
    'charge':(('dream',0.,1.1),*_loop('stars_a','stars_b',times=2)),
    'smash_charge':(('dream',0.,1.1),*_loop('stars_a','stars_b',times=2)),
    'cast':(('dream',0.,.22),('stream_1',.32,.55),('stream_2',.55,.92)),
    'celebrate':_loop('stars_a','stars_b',times=2),
    'dizzy':_loop('dizzy_a','dizzy_b',times=2),
    'death':(('dream',.80,1.1),),
    'getup_attack':(('kick_front',.40,.66),),
    'ledge_getup_attack':(('kick_front',.44,.72),),
}
#: The bone each joint's symbols hang from.
BONES={'near':'near_grip','far':'far_grip','head':'head','hip':'pelvis','chest':'torso','foot':'near_leg_foot'}


def hanger(joint):
    return f'chalk_{joint}'


def maths_art(ctx,zmap):
    del zmap
    f=ctx.fig; j=f.joints; design=f.H/108.; s=design*ctx.cv.unit
    middle=lambda a,b:tuple((x+y)/2. for x,y in zip(j[a],j[b]))
    points={'near':grip_point(f,'right'),'far':grip_point(f,'left'),'hip':middle('right_hip','left_hip'),
            'chest':middle('right_shoulder','left_shoulder'),'foot':j['right_ankle'],
            'head':tuple(a+b for a,b in zip(j['neck'],(0.,-12.*design,0.)))}
    out=[]
    for name,(joint,(dx,dy),paint) in SYMBOLS.items():
        pivot=ctx.p(points[joint]); x,y=ctx.cv.xy(pivot)
        k=ChalkKit(f'chalk-{ctx.view.key}-{name}',ink=old.OUTLINE)
        out.append(Part('chalk_'+name,hanger(joint),81.,[SvgFragment(paint(k),
            f'translate({x+dx*s:.5f} {y+dy*s:.5f}) scale({s:.8f})')],'Chalk - '+name,'chalk_'+name+'_vis',0,
            attachment=(BONES[joint],pivot),depth_layer='fixed'))
    return out


def show(compiled):
    """Add the symbols' visibility to compiled clips."""
    for name,clip in compiled.items():
        for symbol in {s for s,_a,_b in CUES.get(name,())}:
            on=sorted((a,b) for s,a,b in CUES[name] if s==symbol)
            keys=[[0.,float(on[0][0]<=0.),'hold']]
            for a,b in on:
                if a>0.:keys.append([a,1.,'hold'])
                if b<1.:keys.append([b,0.,'hold'])
            clip['channels'][f'chalk_{symbol}_vis']={'keys':keys}
    return compiled
