"""Modular, orthographic incidental structures, with complete severable members.

The joints belong to source geometry. Runtime support, collision, debris and
climbability are deliberately not prescribed by the artwork.
"""
from __future__ import annotations

from functools import partial
import math

import numpy as np

from ._district_props import Piece, targets
from ._severable_art import ArtLayer, draw_layers, layer_anchors
from ._town_kit import scale
from .fantasy_country_props import stone_face, crack, lichen, line, oval, polygon
from .pirate_port_props import sag

WOOD = (142, 100, 65)
IRON = (67, 75, 77)
ROPE = (177, 145, 98)
BAMBOO = (157, 163, 91)
LIMESTONE = (184, 177, 153)
BRICK = (159, 94, 70)
MORTAR = (112, 104, 89)


def member_frame(a, b):
    """Longitudinal/normal coordinates shared by beams, poles and lashings."""
    dx, dy = b[0]-a[0], b[1]-a[1]
    length = math.hypot(dx, dy)
    ux, uy = dx/length, dy/length
    # Select a normal facing the upper-left light where possible.
    nx, ny = -uy, ux
    if nx+ny > 0:
        nx, ny = -nx, -ny
    return length, lambda s, t: (a[0]+ux*s+nx*t, a[1]+uy*s+ny*t)


def nail(c, x, y, r=.85):
    oval(c,x,y,r,r,(48,44,39))
    oval(c,x-.13,y-.14,r*.68,r*.68,IRON)
    oval(c,x-.28,y-.27,r*.31,r*.28,(177,169,145))


def timber(c, a, b, width, color=WOOD, *, tag='beam', nails=(), rough=True):
    """Hewn timber with grain along the member (including diagonal braces)."""
    L,q = member_frame(a,b)
    r=width/2
    rng=c.rand('timber',tag)
    ends = (rng.uniform(-.8,.8),rng.uniform(-.7,.7)) if rough else (0.,0.)
    outline=[q(0,-r),q(L+ends[0],-r),q(L,0),q(L+ends[1],r),q(0,r),q(.5,0)]
    m=c.mask(lambda p:p.poly(outline))
    c.put(m,scale(color,.58))
    c.put(m*c.mask(lambda p:p.poly([q(.5,-r+.65),q(L-.5,-r+.65),q(L-.6,r-.55),q(.7,r-.55)])),color)
    c.put(m*c.mask(lambda p:p.poly([q(0,r-.9),q(L,r-.9),q(L,r),q(0,r)])),scale(color,1.36))
    c.put(m*c.mask(lambda p:p.poly([q(0,-r),q(L,-r),q(L,-r+1.0),q(0,-r+1.0)])),scale(color,.73))
    # A few flowing annual-ring lines and a knot; no random speckles outside the beam.
    grain=[];lights=[]
    knot_s=L*rng.uniform(.27,.72); knot_t=rng.uniform(-r*.36,r*.36)
    for i in range(max(4,int(width*.9))):
        t=-r+.9+(width-1.8)*(i+.5)/max(4,int(width*.9))
        phase=rng.uniform(0,math.tau)
        sign=1 if t>knot_t else -1
        pts=[q(s,t+.30*math.sin(s/7+phase)+sign*r*.20*math.exp(-((s-knot_s)/5.5)**2)) for s in np.linspace(1,L-1,max(8,int(L/2)))]
        (lights if i%3==0 else grain).append(pts)
    c.put(m*c.mask(lambda p:[p.line(pts,.43) for pts in grain]),scale(color,.62),.55)
    c.put(m*c.mask(lambda p:[p.line(pts,.36) for pts in lights]),scale(color,1.42),.58)
    if width>=7 and L>23:
        for rr in (1.0,1.9):
            pts=[q(knot_s+rr*2.1*math.cos(t),knot_t+rr*.55*math.sin(t)) for t in np.linspace(0,math.tau,30)]
            c.put(m*c.mask(lambda p:p.line(pts,.42)),scale(color,.57),.75)
    for x,y in nails:nail(c,x,y)


def rope(c, pts, width=2.0, color=ROPE):
    """Cord with a shaded edge and fine diagonal twist along its path."""
    line(c,pts,width+.6,scale(color,.46))
    line(c,pts,width,color)
    line(c,[(x-.26,y-.32) for x,y in pts],max(.35,width*.27),scale(color,1.33))
    # Arc-length sampling avoids texture frequency depending on tessellation.
    accumulated=0.; next_s=1.5
    stitches=[]
    for a,b in zip(pts,pts[1:]):
        dx,dy=b[0]-a[0],b[1]-a[1]; L=math.hypot(dx,dy)
        if L<.01:continue
        ux,uy=dx/L,dy/L
        while next_s<=accumulated+L:
            s=next_s-accumulated; x,y=a[0]+s*ux,a[1]+s*uy
            r=width*.37
            stitches.append([(x-ux*.46-uy*r,y-uy*.46+ux*r),(x+ux*.46+uy*r,y+uy*.46-ux*r)])
            next_s+=2.7
        accumulated+=L
    c.put(c.mask(lambda p:[p.line(seg,.34) for seg in stitches]),scale(color,.60),.75)


def bamboo(c,a,b,width,*,tag='bamboo',joints=()):
    L,q=member_frame(a,b); r=width/2
    pts=[q(0,-r*.94),q(L,-r),q(L,r*.91),q(0,r)]
    m=c.mask(lambda p:p.poly(pts))
    c.put(m,scale(BAMBOO,.49))
    for low,high,color in [(-.82,-.35,scale(BAMBOO,.79)),(-.35,.34,BAMBOO),(.34,.72,scale(BAMBOO,1.19)),(.72,.94,scale(BAMBOO,.95))]:
        c.put(m*c.mask(lambda p:p.poly([q(.4,r*low),q(L-.4,r*low),q(L-.4,r*high),q(.4,r*high)])),color)
    rng=c.rand('bamboo',tag)
    for s in np.arange(rng.uniform(7,12),L-3,18):
        line(c,[q(s-.6,-r),q(s+.2,0),q(s-.6,r)],1.3,scale(BAMBOO,.55))
        line(c,[q(s+.5,-r*.91),q(s+1.1,0),q(s+.5,r*.91)],.65,scale(BAMBOO,1.31))
    # Draw binders on the front-most member, centered at real crossing points.
    for x,y in joints:
        for off in (-2.1,0.,2.1):
            rope(c,[(x-3.8,y+off-1.0),(x+3.8,y+off+1.0)],1.35)
        rope(c,[(x-2.5,y-3.6),(x+2.4,y+3.5),(x+3.1,y+1.8)],1.25)


def layer(name, fn, *, root=None, joints=()):
    anchors=tuple((f'joint:{key}',pt) for key,pt in joints)
    if root is not None: anchors=(('root',root),)+anchors
    return ArtLayer(name,fn,anchors)


def barricade_parts(_):
    # Freestanding, deliberately rough-sawn, with each plank extending into
    # the stakes. The X members have separate real connections at all ends.
    left,right=(19,84),(101,84)
    ys=(30,48,66)
    parts=[]
    for i,(x,y) in enumerate((left,right)):
        joints=tuple((f'rail{j}_{i}',(x,t)) for j,t in enumerate(ys))
        parts.append(layer(f'stake{i}',partial(timber,a=(x,15+i*2),b=(x,y),width=10,color=(111,77,53),tag=f'stake{i}'),root=(x,y),joints=joints))
    for j,y in enumerate(ys):
        a,b=(8+j*2,y),(112-j*2,y)
        parts.append(layer(f'rail{j}',partial(timber,a=a,b=b,width=11,color=(149+j*4,103+j*4,66+j*3),tag=f'rail{j}',nails=((19,y),(101,y))),joints=((f'rail{j}_0',(19,y)),(f'rail{j}_1',(101,y))) + (((f'brace{0 if j==0 else 1}_0',(19,y)),(f'brace{1 if j==0 else 0}_1',(101,y))) if j in (0,2) else ())))
    # Face braces meet the outer rails and cross one another.
    for i,(a,b) in enumerate((((19,30),(101,66)),((19,66),(101,30)))):
        parts.append(layer(f'brace{i}',partial(timber,a=a,b=b,width=8,color=(174,126,82),tag=f'brace{i}',nails=(a,b)),joints=((f'brace{i}_0',a),(f'brace{i}_1',b))))
    return tuple(parts)


def window_parts(_):
    # One actual open frame, no opaque rectangle pretending to be a window.
    def frame(c):
        for i,(a,b,w) in enumerate((((14,13),(14,83),9),((88,13),(88,83),9),((10,14),(92,14),10),((9,83),(93,83),12))):
            timber(c,a,b,w,(106,79,57),tag=('window',i),rough=False)
        for x in (14,88):
            for y in (14,83):nail(c,x,y,1.2)
    parts=[layer('frame',frame,root=(51,83),joints=tuple((f'board{i}_{j}',(x,y)) for i,(yl,yr) in enumerate(((30,34),(50,46),(68,72))) for j,(x,y) in enumerate(((14,yl),(88,yr)))))]
    for i,(yl,yr) in enumerate(((30,34),(50,46),(68,72))):
        a,b=(7,yl-.3),(95,yr+.3)
        parts.append(layer(f'board{i}',partial(timber,a=a,b=b,width=13,color=(155+i*7,113+i*5,77+i*4),tag=('shutter',i),nails=((14,yl),(88,yr))),joints=((f'board{i}_0',(14,yl)),(f'board{i}_1',(88,yr)))))
    parts.append(layer('diagonal',partial(timber,a=(18,70),b=(84,30),width=8,color=(119,83,55),tag='diagonal',nails=((18,70),(84,30)))))
    return tuple(parts)


def scaffold_parts(_, *, poles=False):
    # A complete bay: deck, two uprights, horizontal tie and X bracing.
    left,right=20,116; top,mid,bottom=17,59,109
    members=[((left,top-6),(left,bottom),8),((right,top-6),(right,bottom),8),((left,mid),(right,mid),7),((left,mid),(right,bottom-5),6),((right,mid),(left,bottom-5),6),((left,top+4),(right,top+4),8)]
    parts=[]
    attachments = {i: [] for i in range(len(members))}
    for i,(a,b,w) in enumerate(members[2:],2):
        for j,pt in enumerate((a,b)):
            key=f'member{i}_{j}'
            attachments[i].append((key,pt))
            attachments[0 if pt[0]==left else 1].append((key,pt))
    # The deck sits across both uprights; it is not a floating strip.
    deck_joints=(('deck_left',(left,15)),('deck_right',(right,15)))
    attachments[0].append(deck_joints[0]);attachments[1].append(deck_joints[1])
    for i,(a,b,w) in enumerate(members):
        ends=(a,b) if i>=2 else ()
        if poles: fn=partial(bamboo,a=a,b=b,width=w,tag=i,joints=ends)
        else: fn=partial(timber,a=a,b=b,width=w,color=WOOD if i<2 else (159,112,71),tag=('scaffold',i),nails=ends)
        parts.append(layer(f'member{i}',fn,root=b if i<2 else None,joints=attachments[i]))
    def deck(c):
        if poles:
            for i,y in enumerate((12,15,18)):
                bamboo(c,(9,y),(127,y),3.4,tag=('deck',i))
        else:
            timber(c,(8,14.5),(128,14.5),8,(169,128,84),tag='deck',rough=False,nails=((20,14.5),(116,14.5)))
    parts.append(layer('deck',deck,joints=deck_joints))
    return tuple(parts)


def molding(c,x,y,w,h,color,tag,*,flipped=False):
    # Horizontal profile, symmetric in elevation and shaded as a cut stone moulding.
    pts=[(x-w/2,y),(x+w/2,y),(x+w/2,y+h*.26),(x+w*.42,y+h*.48),(x+w*.35,y+h*.76),(x+w*.35,y+h),(x-w*.35,y+h),(x-w*.35,y+h*.76),(x-w*.42,y+h*.48),(x-w/2,y+h*.26)]
    if flipped:pts=[(px,2*y+h-py) for px,py in pts][::-1]
    m=stone_face(c,pts,color,tag,bevel=.8)
    c.put(m*c.mask(lambda p:p.line([(x-w*.44,y+h*(.73 if flipped else .27)),(x+w*.44,y+h*(.73 if flipped else .27))],.6)),scale(color,1.26))
    c.put(m*c.mask(lambda p:p.line([(x-w*.34,y+h*(.21 if flipped else .79)),(x+w*.34,y+h*(.21 if flipped else .79))],.8)),scale(color,.64),.7)


def drum(c, x, y0, y1, w0, w1, tag):
    pts=[(x-w0/2,y0),(x+w0/2,y0),(x+w1/2,y1),(x-w1/2,y1)]
    m=c.mask(lambda p:p.poly(pts)); c.put(m,LIMESTONE)
    t=np.clip((c.y-y0)/(y1-y0),0,1); half=(w0+(w1-w0)*t)/2
    u=(c.x-x)/half
    # Cylindrical body and concave flutes, consistent at each drum boundary.
    phase=(u+1)*3.5*math.tau
    shade=.76+.24*np.sqrt(np.clip(1-u*u,0,1))-.13*u-.16*(.5+.5*np.cos(phase))+.055*np.sin(phase)
    rgb=np.clip(np.asarray(LIMESTONE)[None,None,:]*shade[...,None],0,255).astype(np.float32)
    c.paint(m,rgb)
    c.tone(m*(c.noise(('drum',tag),8,13,2)-.5),.10)
    line(c,[(x-w0/2,y0+.25),(x+w0/2,y0+.25)],.55,scale(LIMESTONE,1.20))
    line(c,[(x-w1/2,y1-.3),(x+w1/2,y1-.3)],.60,scale(LIMESTONE,.64))
    if tag==1:crack(c,[(x+w0*.42,y0+4),(x+w0*.25,y0+11),(x+w0*.33,y0+16)],m,width=.65)


def column_parts(_):
    x=34
    def base(c):
        stone_face(c,[(9,122),(59,122),(59,130),(9,130)],LIMESTONE,'column plinth',bevel=1.2)
        molding(c,x,114,42,9,LIMESTONE,'column foot',flipped=True)
        stone_face(c,[(17,109),(51,109),(51,116),(17,116)],scale(LIMESTONE,.91),'column torus',bevel=1.4)
    def cap(c):
        molding(c,x,12,50,11,LIMESTONE,'capital')
        stone_face(c,[(12,6),(56,6),(59,11),(59,15),(9,15),(9,11)],LIMESTONE,'abacus',bevel=1.1)
        for dx in (-12,-6,0,6,12):
            line(c,[(x+dx-1.2,17),(x+dx,20),(x+dx+1.2,17)],.85,scale(LIMESTONE,.63))
    parts=[layer('base',base,root=(x,130),joints=(('drum0',(x,110)),))]
    # Bottom up, slight overlap at the horizontal bedding joints.
    for i,(lo,hi,w0,w1) in enumerate(((80,111,30,34),(50,81,28,30.2),(22,51,27,28.2))):
        # Coincident joint coordinates shared with adjacent piece.
        joints=((f'drum{i}',(x,(110,80.5,50.5)[i])),(f'drum{i+1}',(x,(80.5,50.5,22.5)[i])))
        parts.append(layer(f'drum{i}',partial(drum,x=x,y0=lo,y1=hi,w0=w0,w1=w1,tag=i),joints=joints))
    parts.append(layer('capital',cap,joints=(('drum3',(x,22.5)),)))
    return tuple(parts)


def brick_parts(_):
    # Irregular courses with alternating bonds; exposed broken upper end.
    parts=[]
    rows=[(89,105,[(13,35),(35,58)]),(73,90,[(13,25),(25,47),(47,58)]),(57,74,[(14,36),(36,58)]),(41,58,[(13,26),(26,47),(47,57)]),(25,42,[(14,35),(35,54)]),(14,26,[(14,36)])]
    for row,(top,bottom,spans) in enumerate(rows):
        for j,(l,r) in enumerate(spans):
            def block(c, row=row,j=j,l=l,r=r,top=top,bottom=bottom):
                rng=c.rand('brick',row,j)
                # Mortar bedding stays on each unit, no freestanding mortar layer.
                outline=[(l,top+.4),(r,top),(r,bottom),(l,bottom-.3)]
                if row==5:outline=[(l,top+2),(l+5,top),(l+12,top+3),(r-4,top+1),(r,top+6),(r,bottom),(l,bottom)]
                polygon(c,outline,MORTAR)
                face=[(l+.6,top+1.0),(r-.6,top+.8),(r-.4,bottom-1.35),(l+.5,bottom-1.25)]
                if row==5:face=[(l+.7,top+2.7),(l+5,top+.6),(l+12,top+3.6),(r-4,top+1.7),(r-.6,top+6.5),(r-.6,bottom-1.3),(l+.7,bottom-1.3)]
                col=scale(BRICK,rng.uniform(.82,1.13)); m=stone_face(c,face,col,('brick',row,j),bevel=.65)
                c.tone(m*(c.noise(('brick pits',row,j),10,8,2)-.5),.19)
                if (row+j)%4==0:crack(c,[(l+3,top+2),(l+5,top+6),(l+4,top+9)],m,width=.55)
                if row==0 and j==0:lichen(c,l+5,bottom-4,2.5,m,('brick moss',j))
            parts.append(layer(f'brick{row}_{j}',block,root=((l+r)/2,bottom) if row==0 else None))
    return tuple(parts)


def cargo_net_parts(_):
    # A sagging square mesh under load, with actual rope intersections.
    # Two upper suspension ropes and a continuous, hemmed net body.
    n,m=7,7
    def node(i,j):
        u=i/n; v=j/m
        return (14+104*u+(u-.5)*(-19*v)+2.8*math.sin(v*math.pi)*math.sin(u*math.tau),29+80*v+8*math.sin(math.pi*u)*(1-.5*v))
    lt,rt=node(0,0),node(n,0)
    def net(c):
        for i in range(n+1):
            pts=[node(i,j) for j in range(m+1)]
            rope(c,pts,2.4 if i in (0,n) else 1.25)
        for j in range(m+1):
            pts=[node(i,j) for i in range(n+1)]
            rope(c,pts,2.4 if j in (0,m) else 1.25)
        for i in range(1,n):
            for j in range(1,m):
                x,y=node(i,j); oval(c,x,y,.95,.78,scale(ROPE,.62)); oval(c,x-.16,y-.18,.54,.37,scale(ROPE,1.24))
    def suspension(c, a,b):
        rope(c,sag(a,b,2),2.3)
        x,y=b
        rope(c,[(x-2,y-1),(x+2,y+1),(x-1,y+2)],1.6)
    return (layer('net',net,joints=(('left',lt),('right',rt))),layer('left_sling',partial(suspension,a=(26,4),b=lt),root=(26,4),joints=(('left',lt),)),layer('right_sling',partial(suspension,a=(106,4),b=rt),root=(106,4),joints=(('right',rt),)))


def grave_parts(_, *, kind):
    x=36; ground=88
    color={'round':(154,153,137),'gothic':(135,143,147),'cross':(151,147,128)}[kind]
    def base(c):
        pts=[(12,78),(60,78),(64,84),(62,ground),(10,ground),(8,84)]
        m=stone_face(c,pts,scale(color,.86),('grave base',kind),bevel=1.5)
        lichen(c,18,85,2.7,m,kind)
    def incise(c,pts,width=.85):
        line(c,[(x+.35,y+.5) for x,y in pts],width,scale(color,1.34))
        line(c,pts,width,scale(color,.49))
    def head(c):
        if kind=='round':
            outline=[(17,80),(16,35)]+[(36+20*math.cos(a),35+20*math.sin(a)) for a in np.linspace(math.pi,math.tau,22)]+[(56,80)]
            m=stone_face(c,outline,color,kind,bevel=1.65)
            arch=[(22,68),(22,36)]+[(36+14*math.cos(a),36+14*math.sin(a)) for a in np.linspace(math.pi,math.tau,18)]+[(50,68),(22,68)]
            incise(c,arch)
            # Weathered rosette, small carved epitaph marks rather than fake text.
            for a in np.linspace(0,math.tau,6,endpoint=False):
                oval(c,36+3.7*math.cos(a),35+3.7*math.sin(a),2,1.6,scale(color,.68))
            oval(c,36,35,2.3,2.3,scale(color,1.25))
            for y,l in ((47,16),(52,20),(57,13)):incise(c,[(36-l/2,y),(36+l/2,y)],.65)
        elif kind=='gothic':
            outline=[(15,80),(15,32),(18,30),(18,22),(24,24),(24,17),(36,6),(48,17),(48,24),(54,22),(54,30),(57,32),(57,80)]
            m=stone_face(c,outline,color,kind,bevel=1.35)
            incise(c,[(21,71),(21,35),(36,16),(51,35),(51,71),(21,71)],1.05)
            for s in (-1,1):incise(c,[(36,27),(36+s*9,39),(36+s*7,44),(36,46)],.8)
            incise(c,[(36,27),(36,46)],1.1)
            for y,l in ((55,18),(60,21),(65,13)):incise(c,[(36-l/2,y),(36+l/2,y)],.7)
        else:
            outline=[(27,80),(28,48),(11,48),(11,32),(28,32),(28,12),(44,12),(44,32),(61,32),(61,48),(44,48),(45,80)]
            # Open ring has four genuine apertures between ring and cross.
            ring=c.mask(lambda p:p.ring(36,40,23,7))
            c.put(ring,scale(color,.59));c.put(ring*c.mask(lambda p:p.ring(35.6,39.5,21,4)),color)
            c.put(ring*c.mask(lambda p:p.ring(35.7,39.5,22.3,.65)),scale(color,1.3))
            m=stone_face(c,outline,color,kind,bevel=1.5)
            for a in (0,math.pi/2,math.pi,math.pi*1.5):
                pts=[(36+7*math.cos(t+a),40+7*math.sin(t+a)) for t in np.linspace(-.5,.5,8)]
                incise(c,pts,.8)
            for y in (20,52,60,68):
                incise(c,[(36,y-4),(40,y),(36,y+4),(32,y),(36,y-4)],.75)
        c.tone(m*(c.noise(('grave weather',kind),11,16,3)-.5),.18)
        crack(c,[(51,69),(45,65),(46,59),(42,56)] if kind!='cross' else [(44,73),(38,70),(39,65)],m,width=.7)
        lichen(c,23 if kind!='cross' else 31,74,3.1,m,kind)
    return (layer('plinth',base,root=(x,ground),joints=(('stone',(x,79)),)),layer('headstone',head,joints=(('stone',(x,79)),)))


def piece(frame,factory,traits):
    return Piece(frame,partial(_draw,factory=factory),px=2,traits=traits,sever_parts=len(factory(None)),sever_anchors=layer_anchors(factory))


def _draw(c,_kit,part=None,*,factory):
    draw_layers(c,factory,part)


PIECES={
    'incidental_wood_barricade':piece((0,0,120,90),barricade_parts,('wood','barricade')),
    'incidental_boarded_window':piece((0,0,102,92),window_parts,('wood','window')),
    'incidental_timber_scaffold':piece((0,0,136,114),partial(scaffold_parts,poles=False),('wood','scaffold')),
    'incidental_bamboo_scaffold':piece((0,0,136,114),partial(scaffold_parts,poles=True),('wood','scaffold')),
    'incidental_fluted_column':piece((0,0,68,135),column_parts,('stone','column')),
    'incidental_crumbling_brick_pillar':piece((0,0,72,110),brick_parts,('stone','column')),
    'incidental_hanging_cargo_net':piece((0,0,132,120),cargo_net_parts,('rope','net')),
    'incidental_gravestone_round':piece((0,0,72,93),partial(grave_parts,kind='round'),('stone','grave')),
    'incidental_gravestone_gothic':piece((0,0,72,93),partial(grave_parts,kind='gothic'),('stone','grave')),
    'incidental_gravestone_celtic_cross':piece((0,0,72,93),partial(grave_parts,kind='cross'),('stone','grave')),
}
TARGETS=targets(PIECES,{})
