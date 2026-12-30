"""The power auras the game draws round a body: anime energy, not fire.

Eight styles, one loose texture each (``aura_<style>.png``), every one eight
looping frames, four across and two down, drawn to be held about ten a second:

- ``burst``: broad serrated spikes on a bowl round the body, clear inside it,
  with upright dashes and arcs of lightning before the body;
- ``corona``: the same ring at rest: plain even spikes in one flat colour, and
  light inside that is white at the rim and clears toward the body;
- ``surge``: one teardrop of large curved spikes, clear in its middle and flat on the ground;
- ``soar``: a body on fire that flies: four flat layers of flame from before the body to a ragged tail;
- ``shroud``: a dark painted mass with a ragged edge, a bright inner cloud,
  and motes;
- ``instinct``: a tall column close to the body, white at the skin, with wisps
  that tear upward off it;
- ``drill``: a body that flies: a bow wave ahead of it, bands that turn about
  the line of flight and throw spikes back, and a long tail. Up in its cell is
  back along the flight;
- ``null``: the same flight, with blocks that spin off and are flattened onto
  its line, and broken rings about the fist.

They are data for the ignition shader's ``Aura`` form
(``crates/ambition_render/src/rendering/ignition.wgsl``), not pictures. Red,
green, blue and alpha are the shares of a look's edge, middle, core and spark
colours, and their sum is how much covers, so each style serves every
character in their own colours (``ignition_looks.ron``). A cell covers
:data:`X0` to :data:`X1` across and :data:`Y0` to :data:`Y1` up, in body
heights from between the feet; the shader has the same numbers.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import List

import numpy as np
import yaml
from PIL import Image, ImageDraw, ImageFilter

from ...image_io import save_channels

TARGET_NAME = "power_aura"
INSTALL_SUBDIR = "entities"
FRAMES = 8
GRID = (4, 2)
CELL_HEIGHT = 384
X0, X1, Y0, Y1 = -1.05, 1.05, -.2, 2.05
#: Drawn at this many times its size.
SS = 3


def _down(im,w,h): return np.asarray(im.resize((w,h),Image.LANCZOS),float)/255
def _smooth(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def bowl(q):
    """The curve the spikes stand on, one side of it: out from the feet, up
    past the arms, and in to close over the head."""
    q = np.clip(np.asarray(q, float), 0, 1)
    turn = math.pi * q ** .92
    return .50 * np.sin(turn) ** .78 + .13 * (1 - q) ** 3, -.04 + .74 * (1 - np.cos(turn))


def corona(i, H):
    """Steady power: the calm ring (:func:`burst`)."""
    art=burst(i,H,calm=True)
    return art
def _spark(d,P,rnd,start,n,step,turn,width):
    """One forked arc: a jagged walk that turns back on itself."""
    pts=[np.array(start,float)]; a=rnd.uniform(0,2*math.pi)
    for k in range(n):
        a+=rnd.uniform(-turn,turn); pts.append(pts[-1]+step*rnd.uniform(.6,1.4)*np.array([math.cos(a),math.sin(a)]))
        if k==n//2 and width>1.4: _spark(d,P,rnd,pts[-1],n//3,step*.8,turn,width*.6)
    for k in range(len(pts)-1):
        w=width*(1-.75*k/len(pts)); d.line([P(*pts[k]),P(*pts[k+1])],fill=255,width=max(1,round(w)))
def burst(i, H, calm=False):
    """Broad serrated spikes on a bowl round the body, clear inside it, with dashes and arcs before the body.

    ``calm`` is the corona: plain even spikes in one flat colour, white light
    inside them that is faint at the feet, and no arcs."""
    p=i/FRAMES; u=H*SS/(Y1-Y0); W=round((X1-X0)*H/(Y1-Y0)); key=i%4
    im=Image.new('RGB',(W*SS,H*SS)); d=ImageDraw.Draw(im); P=lambda x,y:((x-X0)*u,(Y1-y)*u)
    DARK,MAIN,LIGHT=((0,255,0),(0,255,0),(0,255,0)) if calm else ((200,55,0),(10,235,10),(0,130,125))
    q=np.linspace(0,1,64); bx,by=bowl(q)
    # The inside is all filled; the fade below clears it round the body.
    d.polygon([P(x+.01,y) for x,y in zip(bx,by)]+[P(-x-.01,y) for x,y in zip(bx[::-1],by[::-1])],fill=MAIN)
    for side in (-1,1):
        spikes=[]
        N=13 if calm else 10
        for c in range(N):
            r=np.random.RandomState(97*key+13*c+(5 if side>0 else 0))
            f=(c+.5+r.uniform(-.28,.28)*(.55 if calm else 1))/N; x,y=map(float,bowl(f)); x2,y2=map(float,bowl(min(f+.02,1.02)))
            off=math.atan2(x2-x,y2-y)                        # the bowl's slope off vertical
            a=off*.50+math.radians(25+r.uniform(-7,8)); L=(.25+.34*math.sin(math.pi*min(1,.14+.62*f)))*r.uniform(.72,1.28)
            if calm: a=off*.56+math.radians(33+r.uniform(-4,4)); L=(.23+(.13 if (c+key)%3==1 else 0))*r.uniform(.82,1.18)*(1 if f>.10 else .6)
            spikes.append((f,x,y,off,a,L,r))
        for f,x,y,off,a,L,r in sorted(spikes,key=lambda t:-t[0]):   # a low spike overlaps the next
            t=np.array([math.sin(off),math.cos(off)]); v=np.array([math.sin(a),math.cos(a)]); o=np.array([x,y])-.035*np.array([t[1],-t[0]])
            wd=.062+.10*L if calm else .105+.17*L; lo,hi,tip=o-t*wd,o+t*wd,o+v*L
            Q=lambda z:P(side*z[0],z[1])
            # Teeth down its outer edge, each a splinter that points the same way.
            for k in range(1 if calm else 6):
                g=k/6; root=lo+(tip-lo)*(g*.78); va=a+math.radians(9+r.uniform(-3,5)); tv=np.array([math.sin(va),math.cos(va)])
                l=L*(.52-.34*g)*r.uniform(.75,1.2); back=root-(tip-lo)*.10
                d.polygon([Q(back-t*.004),Q(root+tv*l),Q(root+(tip-lo)*.14),Q(root+(hi-lo)*.35)],fill=MAIN)
                d.polygon([Q(back),Q(root+tv*l*.96),Q(root+(tip-lo)*.05+tv*.02)],fill=DARK)
            d.polygon([Q(lo),Q(tip),Q(hi)],fill=MAIN)
            d.polygon([Q(lo+(hi-lo)*.16),Q(tip),Q(lo+(hi-lo)*.30)],fill=DARK)
            d.polygon([Q(lo+(hi-lo)*.55),Q(lo+(tip-lo)*.86),Q(lo+(hi-lo)*.74)],fill=LIGHT)
            # Dry brush: the paint runs thin along the stroke and splits at the tip.
            if not calm:
                for k in range(7):
                    g=r.uniform(.04,.96); st=r.uniform(.15,.60); en=min(1.0,st+r.uniform(.30,.55)); w=r.uniform(.012,.035)
                    at=lambda e,g: (lo+(hi-lo)*g)*(1-e)+tip*e
                    d.polygon([Q(at(st,g)),Q(at((st+en)/2,g+w/(.3+L))),Q(at(en,g)),Q(at((st+en)/2,g-w/(.3+L)))],fill=(8,70+int(r.uniform(0,60)),0))
    # The crown: the tallest points, where the two sides meet.
    r=np.random.RandomState(700+key)
    for cx,top,w in ((-.17,1.80,.10),(.18,1.78,.10),(-.05,1.86,.11),(.07,1.93,.12)):
        tip=(cx*1.12+r.uniform(-.03,.03),top-.14+r.uniform(-.07,.08) if calm else top+r.uniform(-.09,.05)); base=1.40-.5*abs(cx)
        d.polygon([P(cx-w,base-.10),P(*tip),P(cx+w,base-.10)],fill=MAIN)
        d.polygon([P(cx+w*.42,base-.06),P(*tip),P(cx+w*.80,base-.08)],fill=DARK); d.polygon([P(cx-w*.45,base-.06),P(tip[0]-.004,tip[1]-.10),P(cx-w*.10,base-.06)],fill=LIGHT)
    art=_down(im,W,H)
    yy,xx=np.mgrid[:H,:W]; x=X0+(xx+.5)*(X1-X0)/W; y=Y1-(yy+.5)*(Y1-Y0)/H
    # A soft light inside the bowl, gone before it reaches the body.
    wall=np.where((y>by[0])&(y<by[-1]),np.interp(y,by,bx),0); within=np.abs(x)<wall; near=np.full(x.shape,9.)
    for px,py in zip(bx,by): near=np.minimum(near,np.hypot(np.abs(x)-px,y-py))
    fade=np.where(within,1-_smooth(.0,.24,near),1.)**1.2
    foot=.12+.88*_smooth(-.02,.45,y)
    if calm: fade=np.where(within,1-_smooth(.0,.20,near),1.)
    art*=fade[...,None]
    cover=np.clip(art.sum(2),0,1); glow=np.asarray(Image.fromarray((cover*255).astype('uint8')).filter(ImageFilter.GaussianBlur(H*.020)),float)/255
    art[...,0]+=.10*glow*(1-cover); art[...,1]+=.24*glow*(1-cover)
    if calm:
        # Light: white where the colour ends, and clearing toward the body.
        light=np.where(within,_smooth(.02,.17,near)*(1-.72*_smooth(.17,.52,near)),0.)*foot
        art[...,2]+=.80*light*(1-np.clip(art.sum(2),0,1)*.6)
    ground=_smooth(-.085,-.035,y); art*=ground[...,None]
    # Dashes in bunches of close upright strokes, before the body too.
    dash=Image.new('L',(W*SS,H*SS)); dd=ImageDraw.Draw(dash)
    for c in range(5 if calm else 8):
        r=np.random.RandomState(c+61); g=(r.uniform()+p*(2 if c%3==0 else 1))%1; cx=(-1 if c%2 else 1)*r.uniform(.05,.44); cy=-.02+(.30 if calm else 1.25)*g; b=int(255*min(1,4*g,4*(1-g)))
        for k in range(r.randint(5,9)):
            l=r.uniform(.07,.21)*(1-abs(k-3)*.12); ox=cx+.0135*(k-3); oy=cy+r.uniform(-.05,.05); w=.0052
            dd.polygon([P(ox-w,oy),P(ox,oy-.02),P(ox+w,oy),P(ox+w*.3,oy+l),P(ox-w*.3,oy+l)],fill=b)
    dash=_down(dash,W,H); art*=(1-dash)[...,None]; art[...,1]+=.72*dash; art[...,2]+=.28*dash
    # Arcs live for two frames and are gone for two.
    arc=Image.new('L',(W*SS,H*SS)); da=ImageDraw.Draw(arc)
    if i%4<2 and not calm:
        r=np.random.RandomState(500+i)
        for c in range(4): _spark(da,P,r,((-1 if c%2 else 1)*r.uniform(.12,.34),r.uniform(.18,1.0)),13,.055,.85,H*SS*.0075)
    core=_down(arc,W,H); halo=np.asarray(Image.fromarray((core*255).astype('uint8')).filter(ImageFilter.GaussianBlur(H*.008)),float)/255
    arc=np.clip(core+.75*halo,0,1); art*=(1-arc)[...,None]
    edge=np.minimum(np.minimum(x-X0,X1-x),np.minimum(y-Y0,Y1-y)); k=np.clip(edge/.05,0,1)
    return np.clip(np.dstack([art,arc]),0,1)*k[...,None]
def fbm(x,y,py,seed,oct=4):
    """Value noise, periodic in y over `py` cells."""
    out=0; amp=.5
    for o in range(oct):
        g=np.random.RandomState(seed+o).uniform(size=(64,py*2**o)); X=x*2**o; Y=y*2**o
        ix,iy=np.floor(X).astype(int),np.floor(Y).astype(int); fx,fy=X-ix,Y-iy; fx,fy=fx*fx*(3-2*fx),fy*fy*(3-2*fy)
        G=lambda a,b:g[a%64,b%(py*2**o)]
        out=out+amp*((G(ix,iy)*(1-fx)+G(ix+1,iy)*fx)*(1-fy)+(G(ix,iy+1)*(1-fx)+G(ix+1,iy+1)*fx)*fy); amp/=2
    return out/(1-.5**oct)
def shroud(i,H):
    """A dark painted mass with a ragged edge that boils upward, a bright inner cloud by the body, and motes."""
    p=i/FRAMES; W=round((X1-X0)*H/(Y1-Y0)); yy,xx=np.mgrid[:H,:W]; x=X0+(xx+.5)*(X1-X0)/W; y=Y1-(yy+.5)*(Y1-Y0)/H
    warp=(fbm(x*3+9,y*2.0-p*4,4*1,11)-.5)
    n=fbm(x*5+20+warp*1.6,(y*2.0-p*4)+warp*.8,4,3); m=fbm(x*9+31+warp*2,(y*4-p*8),8,21)
    e=np.where(y<.95,.40+.16*np.clip(y,0,1),.56*np.sqrt(np.clip(1-((y-.95)/.92)**2,0,1)))*_smooth(-.12,.10,y)
    s=np.where(y>1.86,-1,e-np.abs(x))                                             # inside the mass, and how far
    outer=s+.52*(n-.5)+.16*(m-.5)
    body=_smooth(.0,.022,outer); deep=_smooth(.02,.20,outer)
    band=np.floor(np.clip(m*.6+n*.6,0,1)*5)/5                 # painted in flat tones
    ri=np.sqrt((x/(.20+.10*np.clip(y,0,1)))**2+(np.clip(y-.80,-9,9)/.80)**2)
    inner=1-_smooth(.75,1.30,ri+1.1*(n-.5)+.5*(m-.5)); hot=1-_smooth(.55,.95,ri+.8*(m-.5))
    r=body*(1-inner)*(.90+.10*band); g=body*inner*(1-.55*hot)*.90; c=body*hot*(.22+.30*band)
    motes=np.zeros_like(x)
    for k in range(46):
        q=np.random.RandomState(k+400); cy=(q.uniform()+p*(1+k%2))%1; mx,my=q.uniform(-.5,.5),-.1+1.8*cy; motes=np.maximum(motes,np.clip(1-np.hypot(x-mx,y-my)/q.uniform(.008,.017),0,1)*1.6)
    c=np.clip(c+motes*body,0,1); edge=np.minimum(np.minimum(x-X0,X1-x),np.minimum(y-Y0,Y1-y))
    k=np.clip(edge/.06,0,1)*_smooth(-.09,-.03,y); return np.clip(np.dstack([r,g,c,motes*body*0]),0,1)*k[...,None]
def instinct(i,H):
    """A tall column close to the body: white at the skin, wisps that tear upward off it, and a deep outer smoke."""
    p=i/FRAMES; W=round((X1-X0)*H/(Y1-Y0)); yy,xx=np.mgrid[:H,:W]; x=X0+(xx+.5)*(X1-X0)/W; y=Y1-(yy+.5)*(Y1-Y0)/H
    sway=(fbm(x*2+7,y*2-p*4,4,71)-.5)*.16*np.clip(y,0,2)
    X=x+sway; n=fbm(X*7+20,y*2-p*4,4,5); m=fbm(X*17+31+n*2,y*4-p*8,8,23); f=fbm(X*34+3+m*2,y*8-p*16,8*2//1,37,3)
    ridge=1-np.abs(2*m-1); fine=1-np.abs(2*f-1)
    half=(.17+.12*np.exp(-((y-.62)/.36)**2)+.05*np.clip(y,0,1))*np.where(y>1.02,np.sqrt(np.clip(1-((y-1.02)/.72)**2,0,1)),1)
    s=half-np.abs(X)-1.1*np.clip(y-1.42,0,9)
    lick=s+.30*(n-.5)+.20*(m-.5)
    white=_smooth(-.01,.13,lick)*(.55+.45*_smooth(.35,.75,ridge)); cyan=_smooth(-.075,.0,lick)
    wisps=_smooth(.86,.99,ridge)*_smooth(-.24,-.05,lick)+.6*_smooth(.90,.99,fine)*_smooth(-.16,-.03,lick)
    smoke=_smooth(-.34,.02,lick)*(.35+.5*n)
    c=np.clip(white*.95+.45*wisps*(1-white),0,1); g=np.clip((cyan*.85+.55*wisps)*(1-c),0,1); r=np.clip(smoke*.85*(1-np.clip(c+g,0,1)),0,1)
    sparks=np.zeros_like(x)
    for k in range(20):
        q=np.random.RandomState(k+900); cy=(q.uniform()+p*(1+k%2))%1; mx=q.uniform(-.42,.42)+.03*math.sin(7*cy+k); sparks=np.maximum(sparks,np.clip(1-np.hypot(x-mx,(y-(-.05+1.7*cy))*.6)/q.uniform(.007,.014),0,1)*1.5)
    g=np.clip(g+sparks*(1-c),0,1); edge=np.minimum(np.minimum(x-X0,X1-x),np.minimum(y-Y0,Y1-y)); k=np.clip(edge/.08,0,1)*_smooth(-.10,.06,y+.10*(n-.5)+.05*(m-.5))
    return np.clip(np.dstack([r,g,c,0*x]),0,1)*k[...,None]


def env(h, foot=-.30):
    """Half width of the teardrop at height h. It closes at `foot`."""
    h=np.asarray(h,float); u=np.clip((h-foot)/(1.58-foot),0,1)
    return .43*np.power(np.sin(np.pi*np.power(u,.74)),.85)
def bez(p0,p1,p2,n=18):
    t=np.linspace(0,1,n)[:,None]; return (1-t)**2*p0+2*t*(1-t)*p1+t*t*p2
def spike(side,h,size,lean,foot=-.30):
    """One spike: a wide root on the envelope, a long outer curve and a hollow inner one, to a point that bends up."""
    e=float(env(h,foot)); root_lo=np.array([e*.80,h-.20*size]); root_hi=np.array([float(env(h+.24*size,foot))*.70,h+.24*size])
    tip=np.array([e+lean*size,h+.62*size])
    outer=bez(root_lo,np.array([e+.20*size+lean*.3,h+.10*size]),tip); inner=bez(tip,np.array([e+.02*size,h+.30*size]),root_hi)
    pts=np.vstack([outer,inner,[[0,h+.2*size],[0,h-.2*size]]]); pts[:,0]*=side; return pts
def shapes(phase,k,scale,seed,foot=None):
    """Every polygon of one layer at `phase` (0..1, a loop)."""
    # On the ground the teardrop is cut flat. In the air it closes at `foot`.
    low=-.30 if foot is None else foot; out=[]; hs=np.linspace(-.06 if foot is None else foot,1.50,70); w=env(hs,low)*.93
    out.append(np.vstack([np.c_[-w,hs],np.c_[w,hs][::-1]]))
    for side in (-1,1):
        for i in range(k):
            q=((i+(.5 if side>0 else 0)+phase)/k)%1.0
            h=-.02+1.30*q
            # Small at the feet, largest at the shoulders, thin again at the top.
            size=(.42+.80*math.sin(math.pi*min(q*1.05,1))**.8)*(.90+.16*math.sin(seed+i*2.4+side))
            lean=.17*(1-q)**.7+.01
            out.append(spike(side,h,size*.72,lean,low))
    # The crown: a tall middle point with one to each side, which leap in turn.
    for j,(x,top,wide) in enumerate(((0,1.86,.23),(-.15,1.58,.17),(.16,1.64,.17))):
        leap=.07*math.sin(2*math.pi*(phase+j*.37)); sway=.035*math.sin(2*math.pi*(phase+j*.21))
        tip=np.array([x*1.05+sway,top+leap])
        l=bez(np.array([x-wide,.95]),np.array([x-wide*.55,1.35]),tip); r=bez(tip,np.array([x+wide*.45,1.35]),np.array([x+wide,.95]))
        out.append(np.vstack([l,r]))
    return [np.c_[p[:,0]*scale[0],p[:,1]*scale[1]+scale[2]] for p in out]
def mask(polys,H,ss=3,flat=True):
    s=H*ss/(Y1-Y0); W=round((X1-X0)*s); im=Image.new('L',(W,H*ss)); d=ImageDraw.Draw(im)
    for p in polys: d.polygon([((x-X0)*s,(Y1-y)*s) for x,y in p],fill=255)
    # It stands on the ground, a little under the feet, and is flat there.
    if flat: d.rectangle([0,(Y1+.035)*s,W,H*ss],fill=0)
    return im.resize((round(W/ss),H),Image.LANCZOS)
def blur(m,r): return m.filter(ImageFilter.GaussianBlur(r))
A=lambda m:np.asarray(m,float)/255
def surge(i, H, foot=None):
    """One teardrop of large curved spikes that stream from the feet to a point over the head."""
    p=i/FRAMES; u=H/(Y1-Y0)
    m=mask(shapes(p,5,(1,1,0),0,foot),H,flat=foot is None); inner=mask(shapes((p+.45)%1,5,(.80,.86,.0),2,None if foot is None else foot+.08),H,flat=foot is None)
    f,g=A(m),A(inner)
    depth=np.clip((A(blur(m,u*.045))-.5)*2,0,1)*f       # 0 at the edge, 1 well inside
    deep=np.clip((A(blur(m,u*.13))-.45)/.5,0,1)*f
    line=f*np.clip(1-depth*2.2,0,1)
    inline=g*np.clip(1-np.clip((A(blur(inner,u*.035))-.5)*2,0,1)*2.2,0,1)
    halo=np.clip(A(blur(m,u*.09))*1.1,0,1)*(1-f)
    # Speed lines that race up inside.
    yy,xx=np.mgrid[:H,:f.shape[1]]; x=X0+xx/u; y=Y1-yy/u
    race=np.zeros_like(f)
    for n in range(11):
        r=np.random.RandomState(n+3); cx=r.uniform(-.36,.36); a=(r.uniform()+p*(1+n%2))%1; cy=-.1+1.75*a; ln=r.uniform(.14,.30); wd=.008+.008*r.uniform()
        race=np.maximum(race,np.clip(1-np.abs(x-cx*(1-.45*np.clip(y,0,2)))/wd,0,1)*np.clip(1-np.abs(y-cy)/ln,0,1))
    race*=f
    edge=.50*halo+1.0*line                       # gold
    mid=f*(1-line)*(.80*(1-g)+g*(.26-.20*deep))               # yellow, clearer toward the body
    core=np.clip(g*(1-line)*.05+.95*inline*(1-line)+.9*race,0,1)
    # The halo is gone at the cell's sides, so no cell shows its edge.
    near=np.minimum(np.minimum(x-X0,X1-x),np.minimum(y-Y0,Y1-y))
    return np.dstack([edge,mid,core,0*x])*np.clip(near/.10,0,1)[...,None]


#: How far before the body its fire closes when it flies.
UNDER = -.17
#: The flames of ``soar``, from the back: how many tongues on a side, how wide and how long, where in the loop, and its ink.
FLAMES = ((7, 1.18, 1.03, .0, "edge"), (7, 1.06, .97, .0, "mid"), (6, .86, .84, .37, "spark"), (5, .64, .66, .71, "core"))


def _lick(x, y, size, lean):
    """A piece of flame that has come loose: round below, and a hooked point above."""
    low = bez(np.array([-.5, 0]), np.array([0, -.75]), np.array([.5, 0])); right = bez(np.array([.5, 0]), np.array([.42, .6]), np.array([lean, 1.5])); left = bez(np.array([lean, 1.5]), np.array([-.2, .7]), np.array([-.5, 0]))
    return np.vstack([low, right, left]) * size + np.array([x, y])


def _tongue(x, low, high, wide, bend):
    """A lick inside the fire, from its foot to a bent point."""
    mid = (low + high) / 2; tip = np.array([x + bend, high])
    return np.vstack([bez(np.array([x - wide, low]), np.array([x - wide * 1.5, mid]), tip), bez(tip, np.array([x + wide * .7, mid]), np.array([x + wide, low])), bez(np.array([x + wide, low]), np.array([x, low - wide]), np.array([x - wide, low]))])


def soar(i, H):
    """Real fire round a body that flies: four flat layers of flame, black at the edge and yellow in the heart, that stream from
    ahead of it to a ragged tail, with licks inside and pieces that tear loose. A slow body stands in the same fire, and it rises."""
    p = i / FRAMES; ink = {}
    for k, wide, tall, phase, name in FLAMES:
        polys = shapes((p + phase) % 1, k, (wide, tall, UNDER * (1 - tall)), 3 * k, UNDER)
        if name in ("edge", "mid"):                     # the pieces that tear loose, each with its black edge
            grow = .032 if name == "edge" else 0
            for n in range(9):
                r = np.random.RandomState(40 + n); a = (r.uniform() + p) % 1; side = 1 if n % 2 else -1
                size = (.15 + .07 * r.uniform()) * (1 - a) ** .7 * min(1, a * 6)
                if size > .03: polys.append(_lick(side * (.30 + .30 * r.uniform()) * (1 - .55 * a), .55 + 1.25 * a, size + grow, .35 * side * math.sin(6 * a + n)))
        ink[name] = A(mask(polys, H, flat=False))
    # Licks inside: dark ones that show how fast it streams, and bright ones over them.
    dark, bright = [], []
    for n in range(12):
        r = np.random.RandomState(n + 7); a = (r.uniform() + p * (1 + n % 2)) % 1; x = r.uniform(-.40, .40) * (1 - .45 * a); low = -.05 + 1.35 * a; long = .30 + .28 * r.uniform()
        (dark if n % 3 == 0 else bright).append(_tongue(x, low, low + long, .020 + .022 * r.uniform(), .07 * math.sin(9 * a + n)))
    dark, bright = A(mask(dark, H, flat=False)), A(mask(bright, H, flat=False))
    over = lambda below, above: below * (1 - above)
    bright = bright * ink["spark"]; core = np.clip(over(ink["core"], dark) + bright, 0, 1); spark = over(over(ink["spark"], ink["core"]), np.clip(dark + bright, 0, 1))
    mid = np.clip(over(ink["mid"], ink["spark"]) * (1 - bright) + dark * ink["spark"], 0, 1); edge = over(ink["edge"], ink["mid"])
    u = H / (Y1 - Y0); whole = Image.fromarray((np.clip(ink["edge"], 0, 1) * 255).astype("uint8")); glow = np.clip(A(blur(whole, u * .06)), 0, 1) * (1 - ink["edge"])
    mid = mid + .35 * glow
    yy, xx = np.mgrid[:H, :mid.shape[1]]; x, y = X0 + xx / u, Y1 - yy / u; near = np.minimum(np.minimum(x - X0, X1 - x), np.minimum(y - Y0, Y1 - y))
    return np.dstack([edge, mid, core, spark]) * np.clip(near / .05, 0, 1)[..., None]


#: The nose of the flight shell, ahead of the fist, and where its tail closes.
NOSE, TAIL = -.17, 1.62


def shell(y):
    """Half the width of the flight shell at ``y`` body lengths behind the
    fist: a blunt bow, widest at the shoulders, that closes into the tail."""
    y = np.asarray(y, float)
    bow = np.sqrt(np.clip(1 - ((.36 - np.clip(y, NOSE, .36)) / (.36 - NOSE)) ** 2, 0, 1))
    close = 1 - _smooth(.36, TAIL, y) * .90
    return .43 * np.where(y < NOSE, 0, np.where(y < .36, bow, close))


def swept(phase, k, scale, seed):
    """The shell and its spikes at ``phase`` (a loop). Each spike leaves the
    shell and is laid back by the wind. It runs back and grows as it goes."""
    ys = NOSE + (TAIL - NOSE) * np.linspace(0, 1, 160) ** 2
    w = shell(ys) * scale
    out = [np.vstack([np.c_[-w, ys], np.c_[w, ys][::-1]])]
    for side in (-1, 1):
        for i in range(k):
            q = (i + phase + (.5 if side > 0 else 0)) / k % 1.0
            # Uneven by place and not by spike, so that the loop closes.
            odd = math.sin(2 * math.pi * 3 * q + seed + side)
            y = .02 + 1.18 * q
            size = (.16 + .62 * q ** .8) * (1 + .20 * odd) * (1 - _smooth(.90, 1.0, q))
            lift = (.15 + .05 * odd) * math.sin(math.pi * min(1, .15 + .85 * q)) * scale
            root, back = float(shell(y)) * scale, float(shell(y + .42 * size)) * scale
            tip = np.array([float(shell(y + .5 * size)) * scale + lift, y + size])
            outer = bez(np.array([root * .97, y]), np.array([root + lift * 1.15, y + .38 * size]), tip)
            inner = bez(tip, np.array([back + lift * .25, y + .62 * size]), np.array([back * .86, y + .42 * size]))
            pts = np.vstack([outer, inner, [[0, y + .3 * size], [0, y]]])
            pts[:, 0] *= side
            out.append(pts)
    # The tail: one long point, with a shorter one to each side that leaps.
    for x, end, wide in ((0, 2.02, .12), (-.07, 1.80, .08), (.08, 1.86, .08)):
        end += .05 * math.sin(2 * math.pi * (phase + 3 * x))
        out.append(np.array([[(x - wide) * scale, 1.05], [x * .5, end], [(x + wide) * scale, 1.05]]))
    return out


def stroke(polys, H, ss=2):
    """Filled polygons, in body lengths, as one layer of ink."""
    u = H / (Y1 - Y0); k = u * ss; w = round((X1 - X0) * u)
    im = Image.new('L', (w * ss, H * ss)); d = ImageDraw.Draw(im)
    for poly in polys: d.polygon([((x - X0) * k, (Y1 - y) * k) for x, y in poly], fill=255)
    return A(im.resize((w, H), Image.LANCZOS))


def ribbon(pts, width):
    """A line with a width at each point, as a polygon."""
    pts = np.asarray(pts, float); t = np.gradient(pts, axis=0)
    t /= np.maximum(np.hypot(t[:, 0], t[:, 1]), 1e-6)[:, None]
    n = np.c_[-t[:, 1], t[:, 0]] * np.asarray(width, float).reshape(-1, 1) / 2
    return np.vstack([pts + n, (pts - n)[::-1]])


def broken_rings(p):
    """Rings about the fist, cut into blocks, that turn against each other."""
    out = []
    for c, (r, n, wide) in enumerate(((.12, 3, .010), (.17, 6, .030), (.235, 4, .009), (.27, 8, .020))):
        g = np.random.RandomState(40 * c + 9); spin = 2 * math.pi * p / n * (1 if c % 2 else -1)
        a = np.linspace(spin, spin + 2 * math.pi / n * g.uniform(.45, .78), 16)
        for j in range(n):
            b = a + 2 * math.pi * j / n
            out.append(ribbon(np.c_[r * np.cos(b), .06 + .62 * r * np.sin(b)], np.full(16, wide)))
    return out


#: The bands of the drill.
BANDS = 5


def wound(p):
    """The drill: bands that wind back about the line of flight. Each starts
    thin at the bow, swells, and leaves the shell as a point.

    Returns polygons (far bands, far edges, near bands, near edges)."""
    out = [[], [], [], []]; n = 90; t = np.linspace(0, 1, n)
    y = NOSE + .05 + 1.50 * t ** 1.25
    R = shell(y) * (.96 + .11 * t) + .13 * _smooth(.55, 1, t)
    wide = _smooth(0, .22, t) * .150 * np.sin(math.pi * t ** .62) ** 1.1 * (1 - .25 * t)
    for k in range(BANDS):
        a = 2 * math.pi * ((k + p) / BANDS + .92 * t ** .9)
        x = R * np.cos(a); at = y - .15 * np.sin(a) * (1 - .5 * t)
        for j in range(n - 1):
            side = 2 if math.sin(a[j]) > 0 else 0
            e = min(j + 2, n - 1)
            def strip(lo, hi):
                return np.array([[x[j], at[j] + lo * wide[j]], [x[e], at[e] + lo * wide[e]],
                                 [x[e], at[e] + hi * wide[e]], [x[j], at[j] + hi * wide[j]]])
            out[side].append(strip(-1, 1)); out[side + 1] += [strip(-1, -.62), strip(.18, .30)]
    return out


def _flight(i, H, room=.25):
    """What each flight shares: (p, x, y, soft, core, middle, edge). ``room`` is
    how much the bands thin about the body."""
    p = i / FRAMES; u = H / (Y1 - Y0)
    ink = lambda f: Image.fromarray((np.clip(f, 0, 1) * 255).astype('uint8'))
    soft = lambda f, r: A(blur(ink(f), u * r))
    m = stroke(swept(p, 8, 1.0, 11), H, 3)
    far, far_edge, near, near_edge = (stroke(f, H, 3) for f in wound(p))
    yy, xx = np.mgrid[:H, :m.shape[1]]; x = X0 + (xx + .5) / u; y = Y1 - (yy + .5) / u
    # Under the bow the bands stay inside the shell.
    free = np.maximum(m, _smooth(.42, .70, y))
    far, far_edge, near, near_edge = (f * free for f in (far, far_edge, near, near_edge))
    inner = stroke(swept((p + .4) % 1, 7, .86, 53), H, 3) * m
    seam = inner * np.clip(1 - np.clip((soft(inner, .016) - .5) * 2, 0, 1) * 1.7, 0, 1)
    flame = m; m = np.maximum(m, np.maximum(near, far))
    across = np.abs(x) / np.maximum(shell(y), 1e-3)
    rim = flame * np.clip(1 - np.clip((soft(flame, .016) - .5) * 2, 0, 1) * 1.6, 0, 1)
    # The bow wave: a bright thick cap that thins round the shoulders.
    from_bow = np.hypot(x / .43, (y - .36) / (.36 - NOSE))
    cap = flame * _smooth(.80, .98, from_bow) * (1 - _smooth(.02, .50, y))
    # Thin about the body, so she shows, and full again behind her boots.
    clear = (1 - _smooth(.40, .95, across)) * _smooth(NOSE + .05, .16, y) * (1 - _smooth(.85, 1.20, y))
    # The tail: one long bright line that the drill leaves behind it.
    beat = 1 + .16 * np.sin(2 * math.pi * (2 * y - p))
    thin = .012 + .085 * np.exp(-((y - 1.32) / .30) ** 2)
    tail = np.exp(-(x / (thin * beat)) ** 2) * _smooth(.82, 1.20, y) * (1 - _smooth(1.80, 2.04, y))
    race = np.zeros_like(m)
    for c in range(16):
        r = np.random.RandomState(c + 230); a = (r.uniform() + p * (1 + c % 2)) % 1
        cy = .25 + 1.65 * a; ln = r.uniform(.14, .34); wd = r.uniform(.004, .008); side = 1 if c % 2 else -1
        line = side * (shell(np.clip(y, .2, 9)) * r.uniform(.7, 1.3) + .05)
        race = np.maximum(race, np.clip(1.3 - np.abs(x - line) / wd, 0, 1) * np.clip(1.2 - np.abs(y - cy) / ln, 0, 1))
    halo = np.clip(soft(m, .07), 0, 1) * (1 - m)
    lines = np.maximum(near_edge, np.maximum(.45 * far_edge, .80 * seam) * (1 - near))
    lines = lines * (1 - max(0, room - .25) * clear)
    core = np.clip(np.maximum(cap, np.maximum(m * lines, tail)) + .6 * race * _smooth(.1, .3, y), 0, 1)
    body = np.maximum(near, .55 * far)
    mid = m * np.maximum((.88 - .30 * inner) * (1 - .93 * clear), body * (1 - room * clear))
    edge = np.clip(m * (1 - body) * .40 * (1 - .9 * clear) + rim * .7 + .42 * halo, 0, 1)
    return p, x, y, soft, core, mid, edge


def _inks(x, y, edge, mid, core, spark):
    """The four inks. Spark is over core, core over middle, middle over edge."""
    core = core * (1 - spark); mid = mid * (1 - core) * (1 - spark); edge = edge * (1 - mid) * (1 - core) * (1 - spark)
    near = np.minimum(np.minimum(x - X0, X1 - x), np.minimum(y - Y0, Y1 - y))
    return np.dstack([edge, mid, core, spark]) * np.clip(near / .06, 0, 1)[..., None]


def drill_flight(i, H):
    """Power that flies as a rotation. ``y`` runs back from the leading end: a
    bow wave, the turning drill with its swept spikes, and a long tail."""
    p, x, y, soft, core, mid, edge = _flight(i, H)
    motes = []
    for c in range(20):
        r = np.random.RandomState(c + 77); q = (c * .618 + p) % 1; a = r.uniform(0, 6.283) + 2 * math.pi * p
        at = np.array([float(shell(min(.25 + 1.2 * q, 1.4))) * 1.25 * math.cos(a), .25 + 1.45 * q]); s = r.uniform(.012, .026) * math.sin(math.pi * q)
        motes.append(np.array([at + (0, -2.6 * s), at + (.55 * s, 0), at + (0, 3.4 * s), at - (.55 * s, 0)]))
    return _inks(x, y, edge, mid, core, stroke(motes, H, 3))


def projected(p):
    """Blocks that spin off the drill and fall into a null space: each turns
    about the line of flight, loses its width, and ends as a line on it.
    Returns (solid blocks, flat lines)."""
    solid, flat = [], []
    for c in range(40):
        r = np.random.RandomState(c + 610); q = (c * .618 + p) % 1
        y = .16 + 1.62 * q ** .9; a = r.uniform(0, 2 * math.pi) + 2 * math.pi * p
        fall = float(_smooth(.45, .95, q))
        x = float(shell(min(y, .75))) * r.uniform(.95, 1.45) * math.cos(a) * (1 - fall)
        s = (.020 + .044 * r.uniform() ** 2) * float(_smooth(0, .12, q) * (1 - _smooth(.93, 1, q)))
        if s < .004: continue
        w = s * (.18 + .82 * abs(math.sin(a + 1.1))) * (1 - .93 * fall); h = s * (.9 + 2.6 * fall); slant = .45 * w * (1 if x > 0 else -1)
        (flat if fall > .72 else solid).append(np.array([[x - w - slant, y - h], [x + w - slant, y - h * .8], [x + w + slant, y + h], [x - w + slant, y + h * .8]]))
    return solid, flat


def null_flight(i, H):
    """The same rotation in the Void: blocks spin off it and are projected
    onto the line of flight, and broken rings turn about the fist."""
    p, x, y, soft, core, mid, edge = _flight(i, H, room=.92)
    solid, flat = projected(p); solid, flat = stroke(solid, H, 3), stroke(flat, H, 3)
    rings = stroke(broken_rings(p), H)
    line = np.clip(soft(solid, .006) * 2.4, 0, 1) * (1 - solid)
    core = np.clip(np.maximum(core * (1 - solid), np.maximum(flat, .8 * line)), 0, 1)
    return _inks(x, y, edge * (1 - solid), np.maximum(mid, solid), core, .9 * rings)


STYLES = {"burst": burst, "corona": corona, "surge": surge, "soar": soar, "shroud": shroud, "instinct": instinct, "drill": drill_flight, "null": null_flight}
#: The preview's colours: edge, middle, core and spark, as light.
PREVIEW = {
    "burst": [(.88, .50, .0), (1, .86, .04), (1, .98, .55), (.45, .95, 1.)],
    "corona": [(1, .70, .0), (1, .82, .02), (1, .99, .80), (.45, .95, 1.)],
    "surge": [(1, .46, .02), (1, .76, .07), (1, .98, .74), (.45, .95, 1.)],
    "soar": [(.05, .0, .005), (.95, .035, .012), (1, .66, .14), (1, .45, .08)],
    "shroud": [(.20, .0, .045), (.27, .03, .62), (.95, .50, 1.), (1, 1, 1)],
    "instinct": [(.01, .04, .40), (.10, .52, 1.), (.88, .97, 1.), (1, 1, 1)],
    "drill": [(.42, .0, .02), (1, .08, .06), (1, .80, .62), (1, .93, .85)],
    "null": [(.92, .92, .95), (.004, .004, .006), (1, 1, 1), (1, 1, 1)],
}
SHEET_FILES = (*(f"aura_{style}.png" for style in STYLES), f"{TARGET_NAME}_preview.png", f"{TARGET_NAME}_manifest.yaml")


def render_sheet(style: str) -> Image.Image:
    cells = [STYLES[style](i, CELL_HEIGHT) for i in range(FRAMES)]
    h, w = cells[0].shape[:2]
    sheet = np.zeros((h * GRID[1], w * GRID[0], 4))
    for i, cell in enumerate(cells):
        row, col = divmod(i, GRID[0])
        sheet[row * h:(row + 1) * h, col * w:(col + 1) * w] = cell
    return Image.fromarray((np.clip(sheet, 0, 1) * 255).round().astype("uint8"), "RGBA")


def preview(sheets: dict[str, Image.Image]) -> Image.Image:
    """The first row of each style in its colours, on a dark ground."""
    rows = []
    for style, sheet in sheets.items():
        ink = np.asarray(sheet, float)[: sheet.height // GRID[1]] / 255
        total = ink.sum(2, keepdims=True)
        cover = np.clip(total, 0, 1)
        light = .012 * (1 - cover) + ink @ np.array(PREVIEW[style]) / np.maximum(total, 1e-4) * cover
        rows.append((np.clip(light, 0, 1) ** (1 / 2.2) * 255).astype("uint8"))
    return Image.fromarray(np.vstack(rows))


def render(out_dir: str | Path, **opts) -> List[Path]:
    del opts
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    sheets = {style: render_sheet(style) for style in STYLES}
    paths = [out_dir / name for name in SHEET_FILES]
    for path, sheet in zip(paths, sheets.values()):
        save_channels(sheet, path)
    preview(sheets).save(paths[-2])
    paths[-1].write_text(yaml.safe_dump({
        "generated_by": "ambition_sprite2d_renderer.targets.props.power_aura",
        "target": TARGET_NAME,
        "styles": list(STYLES),
        "frames": FRAMES,
        "grid": list(GRID),
        "cell_body_heights": [X0, X1, Y0, Y1],
        "channels": {"r": "edge", "g": "middle", "b": "core", "a": "spark"},
        "consumer": "crates/ambition_render/src/rendering/ignition.wgsl",
    }, sort_keys=False), encoding="utf8")
    return paths
