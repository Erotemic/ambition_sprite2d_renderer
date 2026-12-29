"""Part-based flight rig for four birds with different wing and body shapes.

The rig controls local pose. The engine controls flight and world motion.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path

from PIL import Image

from ...authoring import rigdoc
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.part_scene import CARTOON, PartScene
from ...authoring.rig import add, frame_phase, lerp, rotate_point as rot, smoothstep, sub
from ...authoring.sheet_build import build_sheet
from ...core.measure import body_metrics_for_box
from . import _art_cast_kit as K

ROWS = list(K.ENEMY_ROWS) + [('turnaround', 5, 85), ('glide', 8, 100)]
LOOPS = set(K.LOOPS) | {'glide'}
TWEENS = [r for r, _, _ in ROWS if r != 'turnaround']


def parrot_bill_outline(length,depth):
    L,D=length,depth
    return [(-4,-D*.40),(L*.24,-D*.72),(L*.66,-D*.58),(L*.98,-D*.21),
            (L*1.02,D*.23),(L*.78,D*.61),(L*.57,D*.74),(L*.64,D*.32),
            (L*.34,D*.14),(-4,D*.08)]


def frigate_bill_outlines(length, depth):
    L, D = length, depth
    upper = [(-3, -D*.36), (L*.24, -D*.48), (L*.81, -D*.36), (L, -D*.03),
             (L*1.025, D*.44), (L*.94, D*.74), (L*.87, D*.41), (L*.88, D*.11), (-3, D*.12)]
    lower = [(-3, -.6), (L*.88, D*.11), (L*.78, D*.32), (L*.12, D*.33), (-3, D*.20)]
    return upper, lower


@dataclass(frozen=True)
class BirdSpec:
    kind: str
    frame: tuple[int, int]
    root: tuple[float, float]
    arm: float
    hand: float
    chord: float
    primary_count: int
    tail: float
    body: tuple[float, float]
    head: tuple[float, float]
    ink: str
    plumage: str
    mid: str
    light: str
    dark: str
    flight: str
    feet: str
    iris: str


PARROT = BirdSpec('parrot', (288, 256), (149., 130.), 32., 46., 22., 7, 29.,
                  (29., 23.), (19., 20.), '#34333b', '#8c929c', '#a4a9b2', '#cbd0d4',
                  '#626975', '#4b535f', '#90868a', '#ede1ad')
CONDOR = BirdSpec('condor', (576, 512), (292., 252.), 92., 94., 58., 8, 54.,
                  (47., 30.), (18., 18.), '#26252a', '#45434a', '#66636b', '#8b868b',
                  '#34333a', '#33323a', '#a59991', '#b47055')
FRIGATE = BirdSpec('frigate', (576, 544), (288., 272.), 91., 110., 33., 7, 101.,
                   (38., 18.), (13., 12.), '#24232c', '#41404a', '#565164', '#756a88',
                   '#33313b', '#34343f', '#a98b90', '#a9a3a2')
EAGLE = BirdSpec('eagle', (464, 408), (232., 204.), 66., 75., 43., 7, 52.,
                 (39., 27.), (23., 19.), '#352a23', '#755137', '#967048', '#b28b57',
                 '#513a2e', '#574436', '#d6ad52', '#e1bd60')


def shape(c, pts, fill, edge=None, w=1.5):
    c.spline_polygon(pts, fill, edge, w, steps=7)


def line(c, pts, fill, w=1.1):
    c.spline_line(pts, fill, w, steps=6)


def feather(c, a, b, width, fill, ink=None, shaft=None, pointed=False):
    """Width is the half width of the vane."""
    dx, dy = sub(b, a)
    d = math.hypot(dx, dy) or 1.
    nx, ny = -dy/d, dx/d
    def q(t, w):
        return (a[0]+dx*t+nx*width*w, a[1]+dy*t+ny*width*w)
    pts = [a,q(.23,-.55),q(.58,-.78),q(.89,-.48),b,
           q(.91,.43),q(.60,.84),q(.19,.58)]
    if pointed:
        pts = [a,q(.22,-.62),q(.57,-.77),q(.85,-.39),b,
               q(.82,.42),q(.48,.74),q(.17,.48)]
    shape(c,pts,fill,ink,1.05)
    if shaft:
        line(c,[q(.15,0),q(.53,.04),q(.87,0)],shaft,.85)


@dataclass
class Pose:
    root: tuple[float, float]
    pitch: float = 0.
    wing: float = -65.
    wrist: float = -13.
    tail: float = 0.
    foot: float = .0
    gape: float = .0
    eye: str = 'open'
    pouch: float = .0
    alarm: bool = False
    opacity: float = 1.
    swipe: float = 0.


class FlightBird:
    def __init__(self, module, spec):
        self.module = module
        self.s = spec

    def pose(self, row, i, n):
        s = self.s
        t = frame_phase(i,n,row in LOOPS)
        a = math.tau*t
        p = Pose(s.root)
        p.pouch = .14
        soaring = s.kind in ('condor','frigate')
        reach = s.kind in ('eagle','condor')
        if row in ('idle','walk','glide'):
            if row == 'glide' or (soaring and row == 'idle'):
                p.wing = -74+5*math.sin(a)
                p.wrist = -19+4*math.sin(a+.4)
                p.pitch = 1+2*math.sin(a)
                p.root = add(s.root,(0,2*math.sin(a)))
            else:
                p.wing = -72+51*math.cos(a)
                p.wrist = -13-23*math.sin(a)
                p.pitch = (5 if row=='walk' else -8)+3*math.sin(a)
                p.root = add(s.root,(3 if row=='walk' else 0,4*math.sin(a-.7)))
            p.tail = 6*math.sin(a-.5) - (9 if s.kind=='frigate' else 0)
        elif row=='notice':
            k=math.sin(math.pi*t)
            p.wing=-65+42*k; p.wrist=-14-17*k; p.pitch=-17*k
            p.root=add(s.root,(-3*k,-4*k)); p.gape=.75*k; p.eye='wide'; p.alarm=True
            p.foot=.22*k; p.tail=-12*k; p.pouch=.15+.85*k
        elif row=='windup':
            p.wing=-31+5*math.sin(a); p.wrist=-32; p.pitch=13.
            p.root=add(s.root,(-5,-3+2*math.sin(a)))
            p.foot=.68 if reach else .1; p.gape=.14; p.eye='narrow'; p.tail=-28; p.pouch=.23
        elif row=='attack_side':
            k=math.sin(math.pi*t)**1.25
            p.root=add(s.root,(17*k,11*k)); p.pitch=14+20*k-25*smoothstep(t)
            p.wing=-31-82*k; p.wrist=-32+15*k; p.gape=.25+.7*k
            p.foot=(.68+.32*k)*(1-smoothstep(max(0.,(t-.65)/.35))) if reach else .15*k
            p.eye='narrow'; p.tail=-22+22*t; p.swipe=k; p.pouch=.10
        elif row=='hit':
            k=math.sin(math.pi*(i+1)/(n+1))
            p.root=add(s.root,(-7*k,-4*k)); p.pitch=-17*k; p.wing=-36; p.wrist=-34
            p.eye='shut'; p.gape=.6*k; p.foot=.4*k
        elif row=='death':
            k=smoothstep(t)
            p.root=add(s.root,(-10*k,24*k)); p.pitch=12+95*k
            p.wing=-31-64*k; p.wrist=-29; p.foot=.55; p.eye='shut'; p.tail=18*k
            p.gape=.3; p.opacity=max(0.,1-max(0.,t-.7)/.3)
        return p

    @staticmethod
    def point(p, offset):
        return add(p.root,rot(offset,p.pitch))

    def wing_geometry(self,p,near,view):
        s=self.s; bx,by=s.body
        if view=='side':
            shoulder=self.point(p,(-bx*.30 if near else bx*.13,-by*(.39 if near else .64)))
            upper=p.pitch+p.wing+(0 if near else 29)
            hand=upper+p.wrist+(0 if near else 14)
            mirror=False
        elif view=='quarter':
            shoulder=self.point(p,(-bx*.22 if near else bx*.30,-by*.42))
            upper,hand=(-66,-85) if near else (39,67)
            mirror=not near
        else:
            shoulder=self.point(p,(-bx*.37 if near else bx*.37,-by*.32))
            upper,hand=(-72,-89) if near else (72,89)
            mirror=not near
        if s.kind=='frigate':
            hand += -14 if not mirror else 14
        wrist=add(shoulder,rot((0,-s.arm),upper))
        tip=add(wrist,rot((0,-s.hand),hand))
        return shoulder,wrist,tip,upper,hand,mirror

    def wing(self,c,p,near,view):
        s=self.s; name='near' if near else 'far'
        shoulder,wrist,_,a,b,mirror=self.wing_geometry(p,near,view)
        shade=not near and view!='front'
        main=s.dark if shade else s.plumage
        cover=s.plumage if shade else s.mid
        rim=s.mid if shade else s.light
        flight=s.flight
        A,H,W=s.arm,s.hand,s.chord
        def P(q): return (-q[0],q[1]) if mirror else q
        def poly(pts,col,edge=None,w=1.35): shape(c,[P(q) for q in pts],col,edge,w)
        def f(a,b,w,col,edge=s.ink,shaft=None,pointed=False):
            feather(c,P(a),P(b),w,col,edge,shaft,pointed)
        # Hand: long overlapping primary feathers. The tip profile differs
        # for the rounded parrot, the slotted raptors and the pointed seabird.
        with c.part(name+'_hand',at=wrist,degrees=b,parent=name+'_wing',key=('hand',shade,mirror)):
            count=s.primary_count
            for j in range(count):
                u=j/(count-1)
                if s.kind=='frigate':
                    end=(-W*.78+W*.99*u,-H*(.44+.67*u))
                    width=W*(.18-.055*u)
                elif s.kind=='parrot':
                    end=(-W*.93+W*1.35*u,-H*(.52+.50*math.sin(math.pi*(.14+.72*u))))
                    width=W*.23
                else:
                    end=(-W*1.08+W*1.56*u,-H*(.47+.62*math.sin(math.pi*(.10+.77*u))))
                    width=W*.17
                f((-W*.2+W*.36*u,-H*(.03+.17*u)),end,width,flight,s.ink,s.dark,
                  pointed=s.kind=='frigate')
            poly([(-W*.38,W*.32),(W*.28,W*.25),(W*.32,-H*.22),(W*.18,-H*.42),
                  (W*.02,-H*.56),(-W*.27,-H*.43),(-W*.52,-H*.15)],main)
            for j in range(6):
                u=j/5
                f((W*(.19-.42*u),-H*(.08+.14*u)),(-W*(.20+.41*u),-H*(.36+.22*u)),W*.19,
                  cover if j%3==0 else main,None)
                line(c,[P((-W*(.15+.41*u),-H*(.31+.22*u))),P((-W*(.20+.41*u),-H*(.36+.22*u)))],s.dark,1.)
            poly([(W*.18,W*.14),(W*.28,-H*.17),(W*.13,-H*.42),(-W*.04,-H*.34),(-W*.16,-H*.06)],cover)
        # Upper wing: flight feathers trail the arm rather than radiating
        # from the shoulder. The coverts hide their roots and the wrist seam.
        with c.part(name+'_wing',at=shoulder,degrees=a,parent='torso',key=('wing',shade,mirror)):
            count=8 if s.kind in ('condor','eagle') else 7
            for j in range(count):
                u=j/(count-1)
                y=-A*u
                f((-W*.12,y),(-W*(.85+.20*u),y-A*.23),W*.20,flight,s.ink,s.dark,
                  pointed=s.kind=='frigate')
            poly([(-W*.41,W*.24),(W*.24,W*.16),(W*.39,-A*.27),(W*.27,-A*.62),
                  (W*.19,-A*1.07),(-W*.29,-A*1.11),(-W*.52,-A*.75),(-W*.65,-A*.30),(-W*.57,-A*.06)],main)
            line(c,[P((W*.20,W*.12)),P((W*.38,-A*.27)),P((W*.27,-A*.62)),P((W*.19,-A*1.04))],s.ink,1.6)
            if s.kind=='condor':
                # White dorsal secondary-covert panel.
                white='#bab8b4' if shade else '#f1eee7'
                for j in range(8):
                    y=-A*(.16+.097*j)
                    f((-W*.07,y+W*.09),(-W*(.72+.04*math.sin(j)),y-A*.17),W*.17,
                      white if j%3 else ('#aeaba8' if shade else '#d7d3cc'),None)
                    line(c,[P((-W*.25,y-A*.035)),P((-W*.60,y-A*.15))],'#a7a5a1',1.05)
            else:
                for j in range(7):
                    u=j/6; y=-A*(.06+.12*j)
                    f((-W*.05,y),(-W*(.52+.12*u),y-A*.16),W*.19,cover if j%3==0 else main,None)
                    line(c,[P((-W*.32,y-A*.09)),P((-W*.57,y-A*.17))],s.dark,.85)
            poly([(W*.20,W*.10),(W*.31,-A*.26),(W*.20,-A*.57),(W*.12,-A*.88),
                  (-W*.09,-A*.76),(-W*.10,-A*.39),(-W*.20,-A*.08)],cover)
            if s.kind=='parrot':
                for j in range(7):
                    y=-A*(.08+.115*j)
                    line(c,[P((W*.12,y)),P((-W*.08,y+W*.13)),P((-W*.29,y+W*.05))],rim,.9)

    def tail(self,c,p,view):
        s=self.s; bx,by=s.body
        pos=self.point(p,(-bx*.80,by*.24) if view=='side' else (-bx*.36,by*.5) if view=='quarter' else (0,by*.53))
        angle=p.pitch+p.tail if view=='side' else 0.
        with c.part('tail',at=pos,degrees=angle,parent='torso',key=('tail',view)):
            L=s.tail
            if s.kind=='frigate':
                for sign in (-1,1):
                    if view=='front':
                        pts=[(-sign*2,0),(sign*4,L*.36),(sign*29,L*.83),(sign*10,L*.52),(0,L*.1)]
                    else:
                        l=L*(1 if view=='side' else .73)
                        pts=[(5,-sign*5),(-l*.38,sign*4),(-l,sign*28),(-l*.58,sign*3),(-l*.31,0)]
                    shape(c,pts,s.dark if sign<0 else s.plumage,s.ink,1.15)
                return
            red=s.kind=='parrot'
            col='#d94139' if red else s.dark
            alt='#ac2d32' if red else s.mid
            for j in range(7):
                v=j-3
                if view=='front':a=(v*1.8,0);b=(v*(4 if red else 5),L*.87-abs(v)*1.5)
                else:
                    l=L*(1 if view=='side' else .72)
                    a=(0,v*1.4); b=(-l+abs(v)*(0.15 if red else 2.),v*(2.4 if red else 4.))
                feather(c,a,b,(4.2 if red else 7.2),col if j%3 else alt,s.ink,alt)

    def torso(self,c,p,view):
        s=self.s; bx,by=s.body
        def Q(pts):return [(x*bx,y*by) for x,y in pts]
        with c.part('torso',at=p.root,degrees=p.pitch,key=('torso',view)):
            if view=='side':
                outline=[(-1.02,.18),(-.91,-.47),(-.45,-.91),(.32,-1.0),(.90,-.55),(1.04,.14),(.68,.80),(.11,1.0),(-.54,.72)]
                if s.kind=='parrot':
                    outline=[(-1.02,.35),(-.78,-.49),(-.28,-.91),(.50,-.92),(.97,-.38),(1.06,.33),(.74,.93),(.14,1.05),(-.55,.80)]
                if s.kind=='frigate':
                    outline=[(-1.08,.19),(-.72,-.62),(.13,-.90),(.76,-.65),(1.13,-.11),(.90,.60),(.25,.87),(-.54,.55)]
            elif view=='quarter':
                outline=[(-.91,.25),(-.77,-.54),(-.28,-.94),(.38,-.9),(.87,-.45),(.93,.25),(.60,.91),(-.04,1.03),(-.66,.65)]
            else:
                outline=[(-.76,-.23),(-.62,-.75),(0,-1.),(.62,-.75),(.76,-.23),(.67,.59),(0,1.05),(-.67,.59)]
            shape(c,Q(outline),s.plumage,s.ink,1.8)
            shape(c,Q([(-.80,-.28),(-.44,-.73),(.21,-.85),(.66,-.54),(.31,-.32),(-.36,-.36)]),s.mid)
            shape(c,Q([(-.77,.37),(-.27,.63),(.35,.63),(.80,.22),(.65,.78),(.11,.95),(-.55,.64)]),s.dark)
            if s.kind in ('parrot','eagle','condor'):
                for j in range(3):
                    for k in range(5):
                        x=(-.50+.23*k+.06*(j%2))*bx; y=(-.21+.25*j)*by
                        if s.kind=='parrot':
                            line(c,[(x-3,y),(x,y+3.1),(x+4,y-.4)],s.light,.95)
                        else:
                            feather(c,(x+2,y-4),(x-4,y+7),3.5 if s.kind=='eagle' else 4.5,s.mid,None)

    def feet(self,c,p,near,view):
        s=self.s; bx,by=s.body; name='near' if near else 'far'
        shaded=not near and view!='front'; color=s.dark if shaded else s.feet
        if view=='side':
            hip=self.point(p,((.20 if near else -.18)*bx,by*.61))
            a = p.pitch + lerp(75, -35, p.foot)
            b = p.pitch + lerp(-104, -61, p.foot)
        else:
            hip=self.point(p,((-1 if near else 1)*bx*.35,by*.65)); a,b=(-14,10) if near else (14,-10)
        # Different leg proportions and foot types. Parrots have two toes
        # forward and two back. The condor has blunt walking claws.
        L=by*(.70 if s.kind=='eagle' else .48 if s.kind=='condor' else .40)
        S=by*(.66 if s.kind=='eagle' else .48 if s.kind=='condor' else .37)
        if s.kind=='frigate': L*=.65; S*=.60
        knee=add(hip,rot((0,L),a)); foot=add(knee,rot((0,S),b))
        with c.part(name+'_thigh',at=hip,degrees=a,parent='torso',key=('thigh',shaded)):
            shape(c,[(-L*.50,-L*.35),(L*.43,-L*.35),(L*.55,L*.24),(L*.27,L),
                     (-L*.27,L),(-L*.55,L*.40)],s.dark if shaded else s.plumage,s.ink,1.2)
        with c.part(name+'_shank',at=knee,degrees=b,parent=name+'_thigh',key=('shank',shaded)):
            c.line([(0,-2),(0,S+1)],s.ink,max(3.,S*.49))
            c.line([(0,-2),(0,S+1)],s.plumage if s.kind=='eagle' else color,max(2.,S*.36))
            if s.kind=='eagle':
                for y in (S*.35,S*.7):line(c,[(-S*.18,y),(0,y+2),(S*.16,y)],s.mid,1.)
        curl=round(1-p.foot,5) if view=='side' else .2
        with c.part(name+'_foot',at=foot,degrees=p.pitch if view=='side' else 0.,parent=name+'_shank',key=('foot',view,near,curl)):
            R=by*(.66 if s.kind=='eagle' else .41 if s.kind=='condor' else .37 if s.kind=='parrot' else .22)
            if view=='front': angles=[55,90,125,245]
            elif s.kind=='parrot':angles=[-15,22,156,194]
            else:angles=[-23,12,42,172]
            for j,theta in enumerate(angles):
                ang=theta+(24*curl if j<3 else -20*curl)
                end=rot((R*(1 if j!=3 else .76),0),ang)
                joint=rot((R*.56,0),ang-12*curl)
                width=max(2.4,R*.31)
                line(c,[(0,0),joint,end],s.ink,width+1.4)
                line(c,[(0,0),joint,end],color,width)
                tip=add(end,rot((R*(.65 if s.kind=='eagle' else .28),0),ang+40))
                shape(c,[add(end,(-1.2,-1.2)),add(end,(1.8,-1)),tip],s.ink)
            c.oval((0,0),max(2.,R*.29),max(2.,R*.26),color,s.ink,.9)
            if s.kind=='eagle':
                # The straps hang from the tarsus, independent of the wing.
                for j in (0,1):
                    line(c,[(-3+j*4,-2),(-5+j*3,10),(-11+j*5,19)],'#b17d50' if near else '#75513b',2.1)

    def head_placement(self,p,view):
        s=self.s; bx,by=s.body
        if s.kind=='condor': offset=(bx*.93,-by*.73)
        elif s.kind=='frigate': offset=(bx*.92,-by*.68)
        elif s.kind=='parrot': offset=(bx*.63,-by*.78)
        else: offset=(bx*.72,-by*.68)
        if view=='quarter':offset=(offset[0]*.44,offset[1])
        elif view=='front':offset=(0,offset[1]*1.10)
        return self.point(p,offset), p.pitch*.50 if view=='side' else 0.

    def head(self,c,p,view):
        s=self.s; bx,by=s.body; hx,hy=s.head
        at,angle=self.head_placement(p,view)
        def Q(pts):return [(x*hx,y*hy) for x,y in pts]
        def H(q):return add(at,rot(q,angle))
        if s.kind=='condor':
            # Bare neck leads into a white, feathered ruff.
            with c.part('neck',at=at,degrees=angle,parent='torso',key=('neck',view)):
                shape(c,Q([(-.85,.02),(-1.05,.98),(-.62,1.62),(.41,1.38),(.70,.68),(.53,-.03)]),'#a27771',s.ink,1.3)
                for j in range(5):
                    y=(.45+j*.14)*hy
                    line(c,[(-hx*.70,y),(-hx*.1,y+2),(hx*.42,y)],'#77535a',1.05)
                for j in range(8):
                    x=(j-3.5)*hx*.25
                    feather(c,(x,hy*.96),(x+2,hy*(1.67-.055*abs(j-3.5))),hx*.21,'#e9e5d8','#999292')
                shape(c,Q([(-.98,.89),(-.58,.73),(.30,.85),(.80,.97),(.76,1.33),(.06,1.55),(-.84,1.25)]),'#f4f0e5',s.ink,1.15)
        if s.kind=='frigate':
            # Inflate the pouch from the throat. It is small in flight.
            amount=round(p.pouch,6)
            with c.part('pouch',at=H((hx*.12,hy*.48)),degrees=angle,parent='head',key=('pouch',view,amount)):
                rx=8+13*amount; ry=7+20*amount
                shape(c,[(-rx*.65,-4),(rx*.66,-4),(rx,ry*.53),(rx*.54,ry*1.31),
                         (-rx*.45,ry*1.27),(-rx,ry*.57)],'#c73137',s.ink,1.45)
                shape(c,[(-rx*.64,ry*.29),(-rx*.08,0),(rx*.42,ry*.24),(rx*.06,ry*.58),(-rx*.52,ry*.66)],'#ef7161')
                line(c,[(-rx*.44,ry*.90),(0,ry*1.12),(rx*.45,ry*.86)],'#8e242f',1.15)
        with c.part('head',at=at,degrees=angle,parent='torso',key=('head',view)):
            if view=='side':
                outline=[(-1.03,.44),(-.90,-.38),(-.52,-.88),(.15,-1.0),(.71,-.72),(.92,-.18),(.86,.47),(.36,.88),(-.39,.89)]
            elif view=='quarter':
                outline=[(-.98,.23),(-.79,-.57),(-.28,-.98),(.39,-.94),(.89,-.47),(1.02,.15),(.72,.68),(.11,.92),(-.61,.73)]
            else:
                outline=[(-.89,.0),(-.63,-.73),(0,-1.),(.63,-.73),(.89,0),(.67,.68),(0,.96),(-.67,.68)]
            col='#b58b80' if s.kind=='condor' else s.plumage
            shape(c,Q(outline),col,s.ink,1.65)
            if s.kind=='condor':
                shape(c,Q([(-.82,-.2),(-.69,-.67),(-.1,-.91),(.47,-.76),(.52,-.31),(-.18,-.17)]),'#c7a69e')
                shape(c,Q([(-.92,.12),(-.70,.43),(-.10,.65),(.59,.40),(.54,.72),(-.08,.86),(-.57,.75)]),'#886e6d')
                # The male comb follows the upper bill, not the top of the neck.
                crest=[(-.3,-.77),(.07,-1.39),(.46,-1.42),(.78,-1.01),(.78,-.53),(.34,-.65)] if view!='front' else [(-.35,-.79),(-.27,-1.36),(.27,-1.36),(.35,-.79)]
                shape(c,Q(crest),'#9f625f',s.ink,1.1)
                for j in range(2):
                    line(c,Q([(-.62,.22+j*.18),(-.29,.36+j*.15),(.24,.31+j*.15)]),'#82585c',.9)
            elif s.kind=='parrot':
                for j in range(5):
                    x=(-.65+j*.27)*hx
                    feather(c,(x,hy*.55),(x-2,hy*1.05),hx*.14,s.plumage,None)
                shape(c,Q([(-.83,-.36),(-.38,-.81),(.18,-.90),(.64,-.61),(.39,-.49),(-.29,-.43)]),s.light)
                for j in range(3):
                    for k in range(3):
                        x=(-.61+k*.21)*hx;y=(-.19+j*.24)*hy
                        line(c,[(x-2.5,y),(x,y+2.6),(x+3,y)],s.light,.85)
                # Bare pale skin extends from each eye toward the cere.
                for j,(x,y) in enumerate(self.eyes(view)):
                    far=view=='quarter' and j==0
                    rx=hx*(.22 if far else .39); ry=hy*(.32 if far else .44)
                    c.oval((x*hx,y*hy+hy*.075),rx,ry,'#f1eee5',s.dark,.75,
                           angle=0 if view=='front' else -14)
                    if not far:
                        for q in range(3):
                            c.disk((x*hx-rx*.51+q*rx*.27,y*hy+ry*.72),.65,'#bab9b5',None)
            elif s.kind=='eagle':
                # Golden hackles run behind the eye, onto the neck.
                for j in range(6):
                    x=(-.84+.18*j)*hx
                    feather(c,(x+4,-hy*.62),(x-5,hy*(.70-.09*j)),hx*.18,'#d8aa5d' if j%2 else '#ba8846',None)
                shape(c,Q([(-.15,-.66),(.52,-.70),(.84,-.23),(.66,.36),(.08,.6),(-.30,.22)]),'#987044')
                # Pushed-back leather hood and its short red plume.
                if view=='side': pts=[(-.96,-.57),(-.75,-1.04),(-.18,-1.13),(.11,-.77),(-.34,-.60)]
                elif view=='quarter':pts=[(-.80,-.64),(-.46,-1.12),(.08,-1.13),(.36,-.79),(-.12,-.55)]
                else:pts=[(-.53,-.69),(-.36,-1.09),(.36,-1.09),(.53,-.69),(0,-.63)]
                shape(c,Q(pts),'#925c3c',s.ink,1.3)
                line(c,Q([pts[1],pts[2],pts[3]]),'#d5a06d',1.2)
                x=-.4*hx if view!='front' else 0.
                feather(c,(x,-hy),(x-8,-hy-17),4.5,'#b84b3c',s.ink)
            else:
                shape(c,Q([(-.79,-.29),(-.35,-.81),(.25,-.87),(.63,-.62),(.26,-.36),(-.28,-.39)]),'#60566d')
        # Mandibles are separate parts attached to the skull.
        if s.kind=='parrot': bill,tip,cere='#494951','#282931','#656570'; length,depth=14,16
        elif s.kind=='condor': bill,tip,cere='#d8cbb1','#b7aa91','#63565a'; length,depth=21,13
        elif s.kind=='frigate': bill,tip,cere='#abaeb6','#757c8a','#9ea2af'; length,depth=39,8
        else: bill,tip,cere='#d6bb78','#3e3b3d','#e1b94f'; length,depth=23,15
        hinge=(hx*.77,hy*.04) if view=='side' else (hx*.62,hy*.06) if view=='quarter' else (0,hy*.03)
        if view=='quarter': length*=.75
        if view=='front':
            d=depth; w=depth*.62
            upper=[(-w,-d*.56),(0,-d*.82),(w,-d*.56),(w*.80,d*.31),(0,d*.87),(-w*.80,d*.31)]
            lower=[(-w*.76,0),(w*.76,0),(w*.58,d*.60),(0,d*.77),(-w*.58,d*.60)]
            hook=[(-w*.72,d*.15),(0,0),(w*.72,d*.15),(0,d*.87)]
            base=[(-w,-d*.56),(0,-d*.82),(w,-d*.56),(w*.7,-d*.15),(-w*.7,-d*.15)]
        else:
            L,D=length,depth
            upper=[(-4,-D*.53),(L*.35,-D*.74),(L*.80,-D*.50),(L,.02*D),(L*.91,D*.55),(L*.72,D*.87),(L*.70,D*.50),(L*.72,D*.12),(L*.10,D*.07),(-4,D*.12)]
            lower=[(-4,-.8),(L*.65,D*.02),(L*.56,D*.35),(L*.10,D*.36),(-4,D*.23)]
            hook=[(L*.57,-D*.58),(L*.80,-D*.50),(L,.02*D),(L*.91,D*.55),(L*.72,D*.87),(L*.70,D*.50),(L*.72,D*.12)]
            base=[(-4,-D*.53),(L*.24,-D*.65),(L*.32,-D*.27),(L*.16,D*.09),(-4,D*.12)]
        if s.kind=='parrot':
            if view=='front':
                w=depth*.40; d=depth
                hinge=(0,hy*.18)
                upper=[(-w,-d*.42),(0,-d*.66),(w,-d*.42),(w*.94,-d*.03),
                       (w*.46,d*.42),(0,d*.67),(-w*.46,d*.42),(-w*.94,-d*.03)]
                lower=[(-w*.75,-1),(w*.75,-1),(w*.57,d*.37),(0,d*.46),(-w*.57,d*.37)]
                hook=[(-w*.55,d*.12),(0,d*.03),(w*.55,d*.12),(0,d*.67)]
                base=[(-w,-d*.42),(0,-d*.66),(w,-d*.42),(w*.69,-d*.19),(-w*.69,-d*.19)]
            else:
                L,D=length,depth
                upper=parrot_bill_outline(L,D)
                lower=[(-4,-.7),(L*.60,D*.12),(L*.51,D*.36),(L*.10,D*.43),(-4,D*.23)]
                hook=[(L*.64,-D*.52),(L*.98,-D*.21),(L*1.02,D*.23),(L*.78,D*.61),
                      (L*.57,D*.74),(L*.64,D*.32),(L*.72,-D*.06)]
                base=[(-4,-D*.40),(L*.20,-D*.65),(L*.34,-D*.35),(L*.19,-D*.01),(-4,D*.08)]
        elif s.kind=='frigate' and view!='front':
            L,D=length,depth
            upper,lower=frigate_bill_outlines(L,D)
            hook=[(L*.82,-D*.34),(L,-D*.03),(L*1.025,D*.44),(L*.94,D*.74),(L*.87,D*.41),(L*.88,D*.11)]
            base=[(-3,-D*.36),(L*.14,-D*.45),(L*.21,-D*.12),(L*.12,D*.13),(-3,D*.12)]
        jaw=H(hinge)
        with c.part('mandible',at=jaw,degrees=angle+p.gape*34,parent='head',key=('mandible',view)):
            shape(c,lower,bill,s.ink,1.15)
        with c.part('bill',at=jaw,degrees=angle,parent='head',key=('bill',view)):
            shape(c,upper,bill,s.ink,1.35);shape(c,base,cere);shape(c,hook,tip)
            if view=='front':
                for x in (-depth*.29,depth*.29):c.oval((x,-depth*.30),1.2,.75,s.ink,None)
            else:
                c.oval((length*.13,-depth*.34),1.45,.9,s.ink,None,angle=12)
                line(c,[(length*.26,-depth*.50),(length*.51,-depth*.44),(length*.75,-depth*.19)],'#a6a3a4' if s.kind=='parrot' else '#e6d6b5',1.)
        with c.part('eyes',at=at,degrees=angle,parent='head',key=('eyes',view,p.eye)):
            for index,(x,y) in enumerate(self.eyes(view)):
                x*=hx;y*=hy
                r=(3.2 if s.kind=='parrot' else 2.8 if s.kind=='eagle' else 2.5 if s.kind=='condor' else 2.2)
                if view=='quarter' and index==0:r*=.72
                if p.eye=='shut':line(c,[(x-r,y),(x,y+1),(x+r,y)],s.ink,1.5);continue
                ry=r*(.65 if p.eye=='narrow' else 1.13 if p.eye=='wide' else .88)
                c.oval((x,y),r+1,ry+.8,s.ink,None)
                c.oval((x,y),r,ry,s.iris,None)
                px=x+(r*.24 if view!='front' else 0.)
                c.disk((px,y),ry*.66,s.ink,None);c.disk((px-.65,y-.75),.7,'#fff5df',None)
                if s.kind in ('eagle','condor'):
                    d=1 if view!='front' or x<0 else -1
                    line(c,[(x-d*(r+2),y-ry-1),(x,y-ry-2),(x+d*(r+1),y-ry*.35)],s.dark,2.1)
        return at

    @staticmethod
    def eyes(view):
        if view=='side':return [( .44,-.25)]
        if view=='quarter':return [( .75,-.34),(-.15,-.26)]
        return [(-.43,-.24),(.43,-.24)]

    def near_feet_above_wing(self,p,view):
        return False

    def scene(self,row,i,n,view='side'):
        s=self.s;p=self.pose(row,i,n)
        if view!='side':p=Pose((self.turn_center,s.root[1]),pouch=.65 if s.kind=='frigate' else .0)
        c=PartScene(self.module,subpixel=True)
        c.contour=CARTOON
        self.wing(c,p,False,view);self.tail(c,p,view);self.feet(c,p,False,view)
        self.torso(c,p,view)
        feet_above=self.near_feet_above_wing(p,view)
        if not feet_above:
            self.feet(c,p,True,view)
        self.wing(c,p,True,view)
        if feet_above:
            self.feet(c,p,True,view)
        at=self.head(c,p,view)
        if p.alarm:
            with c.part('notice_mark',at=add(at,(s.head[0]*.65,-s.head[1]-17)),key='notice'):
                c.poly([(-2.7,-8),(2.7,-8),(1.7,1),(-1.7,1)],'#d65245',s.ink,1.)
                c.disk((0,6),2.1,'#d65245',s.ink,1.)
        if p.swipe>.2:
            with c.part('speed',at=add(p.root,(-s.body[0]-14,0)),key='speed'):
                for j in range(3):c.line([(-17,j*7-7),(3,j*7-10)],(231,225,214,140),1.4)
        if row in ('hit','death'):
            t=frame_phase(i,n,False)
            for j in range(3):
                with c.part('loose_'+str(j),at=add(p.root,(-s.body[0]-12-15*t,(-1+j)*17-13*t)),degrees=30+40*j+75*t,key=('loose',j)):
                    feather(c,(0,0),(-14,0),3.5,s.mid if j%2 else s.dark,s.ink)
        return c,p

    @property
    def turn_center(self):
        return self.s.root[0]

    def body_metrics(self,fw,fh):
        # The wing span is not the collision body. Keep the anchor at the
        # torso centreline, independent of the visible wing pose.
        x,y=self.s.root; bx,by=self.s.body
        box=(int(x-bx),int(y-by),int(x+bx)+1,int(y+by)+1)
        return body_metrics_for_box(box,fw,fh)

    def frame(self,row,i,n):
        if row=='turnaround':
            view='front' if i==2 else 'quarter' if i in (1,3) else 'side'
            c,_=self.scene('idle',0,6,view);im=c.finish()
            if i<2:
                out=Image.new('RGBA',self.s.frame)
                rigdoc.composite_canvas(out,rigdoc.mirrored_canvas(im),(int(2*self.turn_center-self.s.frame[0]),0))
                return out
            return im
        c,p=self.scene(row,i,n);im=c.finish()
        return rigdoc.faded_canvas(im,p.opacity) if p.opacity<1 else im

    def render(self,out_dir,*,rows=ROWS,tween_rows=TWEENS,attack_hitboxes=None,**opts):
        out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True)
        target=self.module.TARGET_NAME; metadata=self.module.ACTOR_METADATA
        transform={}
        out=build_sheet(target=target,rows=rows,render_fn=self.frame,out_dir=out_dir,
                        frame_size=self.s.frame,auto_crop=False,actor_metadata=metadata,
                        body_metrics_fn=self.body_metrics,
                        animation_key_map={name:name for name,_,_ in rows},parts=True,
                        attack_hitboxes=attack_hitboxes,frame_transform_out=transform,tween_rows=tween_rows)
        parts=publish_rig_flipbook(target,rows,self.frame,out,transform,out_dir,
                                   tween_rows=tween_rows,require_parts=True)
        return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())
