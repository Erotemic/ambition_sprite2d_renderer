"""Decorative Magic Dimension elevations for the maximalist scenery pass.

All artwork is frontal XY, with independently placed cards.  Shapes on the
back walls, flower banks and skyline are scenery, not gameplay objects.
"""
from functools import partial
from math import sin, cos, pi
from random import Random
from PIL import Image, ImageChops

from ...authoring.common_draw import Canvas
from ._flat_scenery_art import flat_art
from ._incidental_prop_art import PropArt, targets
from ._scenery_surface_art import curve, tint
from .magical_landscape_layers import star, window, roof

INK = '#654579'
GOLD = '#ffd37b'
CREAM = '#fff0c5'


def petals(c,x,y,r,col,kind=0):
    for i in range(5 if kind==0 else 7):
        a=i*2*pi/(5 if kind==0 else 7)-pi/2
        c.oval((x+cos(a)*r*.56,y+sin(a)*r*.56),r*.49,r*.32,col,INK,.85,angle=a*180/pi)
    c.disk((x,y),r*.30,GOLD,INK,.8)
    c.disk((x-r*.08,y-r*.08),r*.11,CREAM,None)


def leaf(c,x,y,dx,dy,w,col):
    c.poly(curve([(x,y),(x+dx*.28-dy*w,y+dy*.28+dx*w),(x+dx,y+dy),(x+dx*.35+dy*w,y+dy*.35-dx*w),(x,y)]),col,None)
    c.line([(x,y),(x+dx*.81,y+dy*.81)],tint(col,CREAM,.32),.85)


def flowering_tree(c,variant):
    w,h=c.size; rng=Random(4241+variant); x=w*.50; base=h-15
    bark=['#985e97','#73558d','#a16a98'][variant]; shade=tint(bark,INK,.30)
    col=[('#d379b2','#ec9fca','#f9cee4'),('#489f9b','#81d3bd','#bef1c2'),('#9f7aca','#d5a4ed','#f1c5ed')][variant]
    trunk=curve([(x-29,base),(x-18,base-45),(x-15,base-125),(x-25,base-220),(x-10,base-302),(x+15,base-290),(x+14,base-216),(x+21,base-124),(x+16,base-52),(x+38,base)])
    c.poly(trunk,bark,shade,2.5)
    for side,yy in ((-1,base-238),(1,base-265),(-1,base-314),(1,base-326)):
        c.line(curve([(x,yy+70),(x+side*32,yy+18),(x+side*74,yy-15),(x+side*104,yy-58)]),bark,15)
    c.line(curve([(x-8,base-12),(x-6,base-110),(x+3,base-220),(x-6,base-270)]),tint(bark,CREAM,.35),3)
    for k,(dx,dy,rx,ry) in enumerate([(-96,-251,83,75),(83,-244,83,80),(-64,-330,98,83),(62,-340,91,81),(0,-284,120,110),(0,-368,88,68)]):
        cx=x+dx;cy=base+dy
        shape=[(cx+rx*cos(a)*(1+.052*sin(a*7+k)),cy+ry*sin(a)*(1+.055*cos(a*8-k))) for a in [i*2*pi/72 for i in range(72)]]
        c.poly(shape,col[k%2],tint(col[0],INK,.15),1.4)
        c.oval((cx-rx*.19,cy-ry*.24),rx*.65,ry*.56,col[min(2,k%2+1)],None)
        for i in range(12):
            a=rng.uniform(0,2*pi);rad=rng.uniform(.14,.77); xx=cx+cos(a)*rx*rad;yy=cy+sin(a)*ry*rad
            if variant==1:star(c,xx,yy,rng.uniform(4,8),rng.choice((CREAM,GOLD,'#eea9c8')))
            else:petals(c,xx,yy,rng.uniform(4,8),rng.choice((CREAM,'#ffeddc','#f5e7a0',col[2])),i%2)
    for side in (-1,1):
        for j in range(4):
            yy=base-28-j*25
            leaf(c,x+side*10,yy,side*(26+8*(j%2)),-18,.20,'#6fb4a1')


def flower_bank(c,variant):
    w,h=c.size; rng=Random(677+variant); floor=h-12
    pal=('#d86ba7','#ffacd1','#f9d477','#b9a0f1','#f8ead4','#6ed2b8')
    for i in range(26):
        x=25+i*(w-50)/25+rng.uniform(-6,6); height=rng.uniform(.30,.72)*h
        if variant==1:height*=.83
        dx=rng.uniform(-18,18); y=floor-height
        c.line(curve([(x,floor),(x+dx*.7,floor-height*.54),(x+dx,y)]),'#438c89',2.8)
        leaf(c,x+dx*.3,floor-height*.27,-rng.uniform(12,24),-rng.uniform(8,20),.34,'#67bea5')
        leaf(c,x+dx*.4,floor-height*.47,rng.uniform(10,22),-rng.uniform(12,24),.30,'#9ed7ad')
        r=rng.uniform(6,12)
        if i%4==0:star(c,x+dx,y,r,pal[i%6],INK)
        else:petals(c,x+dx,y,r,pal[i%6],i%2)
    for i in range(54):
        x=rng.uniform(24,w-24);y=floor-rng.uniform(10,h*.29);dx=rng.uniform(-18,18)
        c.poly([(x-3,floor),(x+dx,y),(x+4,floor)],rng.choice(('#3f8e87','#66b29f','#9fc9a3')),None)


def spires(c,variant):
    w,h=c.size; floor=h-14
    buildings=[(44,133,282,0),(161,94,351,1),(248,152,240,2),(382,104,400,0),(479,133,310,1),(596,112,255,2),(696,137,340,0)]
    if variant: buildings=[(34,137,226,2),(148,126,310,0),(264,98,394,1),(357,155,263,2),(496,110,335,0),(593,110,250,2),(692,134,380,1)]
    for j,(x,bw,bh,kind) in enumerate(buildings):
        cx=x+bw*.5; top=floor-bh; eave=top+bh*.32
        wall=['#d991be','#abaddb','#8fcac4','#e6c0a9'][j%4]; tile=['#9059a7','#568fa7','#bd679f','#8674bd'][j%4]
        c.poly([(x+5,eave),(x+bw-5,eave),(x+bw-5,floor),(x+5,floor)],wall,INK,2)
        if kind==0:
            pts=curve([(x,eave),(cx-bw*.23,eave-28),(cx-6,top+18),(cx,top),(cx+8,top+22),(cx+bw*.23,eave-28),(x+bw,eave)])
            c.poly(pts+[(x+bw,eave+8),(x,eave+8)],tile,INK,2)
            for i in range(1,4):
                yy=eave-(eave-top)*i*.20; span=bw*(1-i*.21)*.40
                c.line(curve([(cx-span,yy),(cx,yy+4),(cx+span,yy)]),tint(tile,CREAM,.45),1.5)
        elif kind==1:
            roof(c,x,x+bw,top+15,eave,tile,1)
            c.disk((cx,eave+37),16,'#6777ab',CREAM,2)
            star(c,cx,eave+37,10,GOLD)
        else:
            roof(c,x,x+bw,top,eave,tile,0)
        c.line([(x+3,eave+8),(x+bw-3,eave+8)],CREAM,4)
        c.line([(cx,top+3),(cx,top-13)],INK,2)
        star(c,cx,top-19,8,GOLD)
        for y in range(int(eave+63),int(floor-48),78):
            for u in (.28,.72):window(c,x+bw*u,y,19,32)
            c.line([(x+8,y+42),(x+bw-8,y+42)],tint(wall,INK,.29),2)
        for u in (.12,.88):c.line([(x+bw*u,eave+12),(x+bw*u,floor)],tint(wall,CREAM,.39),2)
    c.line([(25,floor),(w-22,floor)],'#a684ac',3)


def garland(c,variant):
    w,h=c.size; rng=Random(22+variant)
    # A festive background street canopy on its own poles, no floating line.
    for x in (24,w-24):
        c.line([(x,h-13),(x,26)],'#956d9e',6)
        c.line([(x-1,h-13),(x-1,29)],'#e5b9d5',1.4)
        star(c,x,20,9,GOLD)
    for j in range(2):
        pts=[(24+(w-48)*i/80,42+j*28+sin(i*pi/80)*(34+j*8)) for i in range(81)]
        c.line(pts,'#7c558f',1.5)
        for i in range(4,79,7):
            x,y=pts[i]; v=9+(i%3)*3
            if (i+j)%3: c.poly([(x-v*.55,y),(x+v*.55,y),(x,y+v*1.2)],rng.choice(('#dc7daf','#f9ce7b','#6cbbb5','#ae9ce2')),None)
            else:star(c,x,y+8,v*.65,GOLD)


def fungi(c,variant):
    w,h=c.size; floor=h-12
    specs=[(.16,.57,.18,0),(.31,.93,.22,1),(.53,.70,.25,2),(.73,.85,.18,0),(.86,.49,.13,1)]
    if variant:specs=[(.17,.77,.19,2),(.33,.55,.17,1),(.51,.91,.22,0),(.72,.62,.20,2),(.86,.79,.13,1)]
    rng=Random(582+variant)
    for j,(u,v,width,k) in enumerate(specs):
        x=u*w; ht=v*h; rad=w*width*.63; rim=floor-ht*.58
        stem=curve([(x-rad*.25,floor),(x-rad*.16,rim+8),(x+rad*.08,rim),(x+rad*.19,rim+13),(x+rad*.28,floor)])
        c.poly(stem,'#dfc2d1','#a48aab',1.6)
        c.line([(x-rad*.07,rim+14),(x-rad*.13,floor-7)],'#f8e4d7',3)
        caph=ht*.41
        if k==0: arch=curve([(x-rad,rim),(x-rad*.78,rim-caph*.63),(x-rad*.32,rim-caph*.93),(x+rad*.20,rim-caph),(x+rad*.73,rim-caph*.62),(x+rad,rim)])
        elif k==1: arch=curve([(x-rad,rim),(x-rad*.60,rim-caph*.26),(x-rad*.30,rim-caph*.80),(x+rad*.02,rim-caph),(x+rad*.36,rim-caph*.70),(x+rad,rim)])
        else:arch=curve([(x-rad,rim),(x-rad*.9,rim-caph*.35),(x-rad*.35,rim-caph*.57),(x+rad*.3,rim-caph*.56),(x+rad*.92,rim-caph*.31),(x+rad,rim)])
        col=['#d36baf','#8d78c9','#69aeba'][k]
        c.oval((x,rim),rad*.98,ht*.055,'#bd96bc',INK,1)
        for n in range(7):c.line([(x,rim-1),(x-rad*.81+rad*1.62*n/6,rim+ht*.032)],'#e8c4df',.8)
        c.poly(arch+[(x+rad,rim+3),(x-rad,rim+3)],col,INK,1.6)
        c.line(arch[6:-6],tint(col,CREAM,.38),2.6)
        for i in range(7):
            xx=x+rng.uniform(-.58,.58)*rad; yy=rim-rng.uniform(.12,.30)*caph; r=rng.uniform(4,10)
            c.oval((xx,yy),r,r*.68,'#f9e7c9',None)


def desert_spires(c,variant):
    w,h=c.size; floor=h-12
    rng=Random(940+variant)
    specs=[(.10,.48,.11),(.27,.74,.17),(.47,.54,.13),(.64,.94,.19),(.84,.59,.15)]
    if variant: specs=[(.11,.69,.12),(.32,.94,.16),(.54,.58,.17),(.73,.78,.15),(.89,.44,.09)]
    for j,(u,v,width) in enumerate(specs):
        x=w*u;r=w*width*.56;ht=h*v;top=floor-ht
        pts=curve([(x-r,floor),(x-r*.67,floor-ht*.28),(x-r*.46,top+ht*.25),(x-r*.82,top+ht*.15),(x-r*.54,top+ht*.06),(x+r*.20,top+4),(x+r*.80,top+ht*.12),(x+r*.50,top+ht*.27),(x+r*.60,floor-ht*.25),(x+r,floor)])
        c.poly(pts,'#b771a5' if j%2 else '#d58c9c','#a96996',1.5)
        # Follow the width of the eroded vertical profile with curved strata.
        for k in range(5):
            yy=top+ht*(.27+k*.135); half=r*(.43+k*.095)
            c.line(curve([(x-half,yy-4),(x-half*.3,yy+3),(x+half*.3,yy-2),(x+half,yy+5)]),('#efb7a4','#f4cea2','#a86f9e')[k%3],3+k%2)
        c.line(curve([(x-r*.35,top+ht*.29),(x-r*.30,top+ht*.53),(x-r*.41,floor-8)]),'#e7a5ae',2)
        for _ in range(6):
            yy=rng.uniform(top+ht*.33,floor-13);xx=x+rng.uniform(-.25,.25)*r
            c.line([(xx,yy),(xx+5,yy+1)],'#edb6b3',1)


def desert_bloom(c,variant):
    w,h=c.size;floor=h-23; rng=Random(921+variant)
    for i,(u,v) in enumerate(((.19,.55),(.38,.83),(.61,.60),(.80,.72))):
        x=u*w; ht=h*v; top=floor-ht; col=['#74ad9b','#4caeaa','#92c5ad','#bc8dc2'][(i+variant)%4]
        # Flat side-elevation of branched, lobed succulents.
        c.line(curve([(x,floor),(x-3,top+ht*.65),(x+4,top+ht*.25),(x,top+14)]),col,23)
        for side in (-1,1):
            y=top+ht*(.48+(.12 if side==1 else 0)); dx=side*rng.uniform(28,43)
            c.line(curve([(x,y+22),(x+dx*.75,y+11),(x+dx,y-8),(x+dx,y-24)]),col,15)
            c.line([(x+dx-2,y-19),(x+dx-2,y-6)],tint(col,CREAM,.5),1.6)
            petals(c,x+dx,y-29,10,'#f1a1ce' if i%2 else '#f7d479')
        c.line([(x-5,top+24),(x-5,floor-7)],tint(col,CREAM,.48),2)
        petals(c,x,top+9,12,'#f7cbd0' if i%2 else '#ffdf91')
        for j in range(3):star(c,x+rng.uniform(-5,6),top+ht*(.30+j*.19),3.6,CREAM)


def crystal_bed(c,variant):
    w,h=c.size;floor=h-12;rng=Random(990+variant)
    for i in range(9):
        x=30+i*(w-60)/8; ht=rng.uniform(h*.28,h*.78); rx=rng.uniform(8,19); drift=rng.uniform(-13,13)
        col=('#9c78c8','#61b9bc','#d68bbd','#efbe85')[(i+variant)%4]
        q=[(x-rx,floor),(x-rx*.8+drift,floor-ht*.80),(x+drift,floor-ht),(x+rx*.72+drift,floor-ht*.77),(x+rx,floor)]
        c.poly(q,col,INK,1.2)
        c.poly([q[0],q[1],q[2],(x+drift*.6,floor-ht*.68),(x,floor)],tint(col,CREAM,.55),None)
        c.line([q[2],(x+drift*.6,floor-ht*.68),(x,floor-2)],tint(col,CREAM,.68),1)


def comet(c,variant):
    w,h=c.size; end=(w-46,44 if not variant else h-42); start=(24,h-32 if not variant else 35)
    for j,col in enumerate(('#bf9de1','#e6a8d0','#f7c5ad','#fbe9b9')):
        yoff=(j-1.5)*12; q=curve([(start[0],start[1]+yoff*.15),(w*.28,h*.56+yoff),(w*.60,h*.50+yoff),(end[0]-20,end[1]+yoff*.45)])
        c.line(q,col,4.5-j*.7)
    star(c,*end,17,GOLD,CREAM)
    rng=Random(54+variant)
    for i in range(9):star(c,rng.uniform(28,w-58),rng.uniform(28,h-28),rng.uniform(2.8,5.3),CREAM)


def cloud_turrets(c,variant):
    w,h=c.size;rng=Random(724+variant);floor=h-14
    specs=[(.13,.52,.09),(.25,.80,.12),(.40,.59,.15),(.56,.88,.13),(.72,.62,.15),(.88,.51,.10)]
    if variant:specs=[(.10,.60,.09),(.27,.62,.15),(.44,.89,.13),(.60,.66,.14),(.76,.79,.11),(.90,.46,.08)]
    for x,v,r in specs:
        x*=w;r*=w;ht=v*h;top=floor-ht
        for j,(dx,dy,rx,ry) in enumerate(((-.25,.68,.73,.27),(.30,.73,.67,.24),(0,.48,.70,.37),(-.16,.22,.53,.22),(.12,.26,.51,.24))):
            y=top+ht*dy;xx=x+r*dx
            c.oval((xx,y+7),rx*r,ry*ht,'#be9cd7',None)
            c.oval((xx,y),rx*r,ry*ht,'#e6c9ef',None)
            c.oval((xx-r*.07,y-ry*ht*.23),rx*r*.82,ry*ht*.65,'#fff0e3',None)
        for j in range(3):
            xx=x+rng.uniform(-.44,.44)*r; yy=top+ht*rng.uniform(.27,.66)
            c.line(curve([(xx-8,yy),(xx,yy-3),(xx+8,yy)]),'#f3e0ed',1.7)


def cave_relief(c,variant):
    w,h=c.size; floor=h-12; rng=Random(540+variant)
    # Mineral bands run through a large uneven rock silhouette. Not a platform.
    crest=curve([(16,h*.81),(w*.10,h*.40),(w*.24,h*.18),(w*.38,h*.25),(w*.51,h*.11),(w*.67,h*.27),(w*.80,h*.22),(w-16,h*.65)])
    if variant:crest=curve([(16,h*.51),(w*.13,h*.26),(w*.27,h*.35),(w*.43,h*.16),(w*.56,h*.22),(w*.70,h*.09),(w*.86,h*.32),(w-16,h*.72)])
    c.poly(crest+[(w-16,floor),(16,floor)],'#50375f','#76508b',2)
    for frac,col in ((.12,'#684579'),(.23,'#80568f'),(.34,'#5f4078'),(.47,'#9865a0'),(.51,'#725284'),(.67,'#583d71'),(.83,'#76568b')):
        line=[(x,y+(floor-y)*(frac+.028*sin(x*.024+frac*8))) for x,y in crest]
        c.poly(line+[(w-16,floor),(16,floor)],col,None)
    for i in range(65):
        x=rng.uniform(38,w-38);y0=min(crest,key=lambda p:abs(p[0]-x))[1];y=rng.uniform(y0+12,floor-15)
        c.line([(x-3,y),(x+3,y-2),(x+9,y)],rng.choice(('#a779ae','#85689d','#6f5084')),1.1)
    for i in range(12):
        x=rng.uniform(40,w-40);y0=min(crest,key=lambda p:abs(p[0]-x))[1];y=rng.uniform(y0+20,floor-25)
        star(c,x,y,rng.uniform(3,7),rng.choice(('#d6b2e3','#e9bd99','#afbadf')))
    # Mineral veins, with tiny trapped stars rather than loose pickups.
    for k,(u,v,rx,ry) in enumerate(((.19,.63,43,30),(.46,.71,53,40),(.74,.57,38,28))):
        cx=w*u;cy=h*v; y0=min(crest,key=lambda p:abs(p[0]-cx))[1]
        if cy-ry<y0+12:continue
        contour=[(cx+rx*cos(t)*(1+.12*sin(5*t+k)),cy+ry*sin(t)*(1+.09*cos(6*t))) for t in [i*2*pi/64 for i in range(64)]]
        c.poly(contour,'#463157','#b27cac',2)
        c.line(contour,'#a377af',3,closed=True)
        inner=[(cx+(x-cx)*.78,cy+(y-cy)*.78) for x,y in contour]
        c.line(inner,'#b687b6',1.2,closed=True)
        star(c,cx,cy,min(rx,ry)*.45,'#a588c3','#c0a5d4')
        for dx,dy in ((-.43,-.20),(.38,.24),(.08,-.50)):
            c.disk((cx+rx*dx,cy+ry*dy),2.7,'#d4b5cd',None)
    # A soft side transition lets independent wall elevations overlap without
    # a hard rectangular edge. Alpha depends only on local art coordinates.
    fw,fh=c.image.size; mask=Image.new('L',(fw,1))
    mask.putdata([round(255*min(1,max(0,min(x,fw-1-x)/(fw*.13)))**.8) for x in range(fw)])
    c.image.putalpha(ImageChops.multiply(c.image.getchannel('A'),mask.resize((fw,fh))))


def cave_crown(c,variant):
    w,h=c.size; rng=Random(631+variant)
    profile=curve([(14,24),(w*.10,40),(w*.22,26),(w*.36,63),(w*.49,43),(w*.64,79),(w*.78,35),(w*.88,54),(w-14,30)])
    c.poly([(14,10),(w-14,10)]+profile[::-1],'#48305f',None)
    c.line(profile,'#845b99',3)
    for j in range(9):
        x=w*(.07+.106*j);top=min(profile,key=lambda p:abs(p[0]-x))[1];length=rng.uniform(38,h-35-top);r=rng.uniform(10,26);dx=rng.uniform(-12,12)
        q=curve([(x-r,top-6),(x-r*.55,top+length*.43),(x+dx,top+length),(x+r*.43,top+length*.45),(x+r,top-6)])
        c.poly(q,'#66437e','#513461',1.1);c.line([(x-r*.42,top+4),(x+dx-2,top+length-5)],'#a075b0',1.2)
        if j%2==0:
            # Golden star blossoms grow on fine hanging roots, not objects.
            yy=min(h-17,top+length+22);c.line(curve([(x,top),(x+8,top+length*.44),(x+dx,yy-7)]),'#aa82bd',2)
            star(c,x+dx,yy,7+(j%3)*2,'#f3c57d', '#ae7c9e')


def cave_roots(c,variant):
    w,h=c.size; rng=Random(488+variant)
    for j in range(7):
        x=w*(.12+j*.125);length=rng.uniform(h*.50,h*.91);dx=rng.uniform(-30,30);r=rng.uniform(3,8)
        q=curve([(x,13),(x+dx*.2,length*.30),(x-dx*.2,length*.55),(x+dx,length)])
        c.line(q,'#775197',r*1.8);c.line([(a-1.4,b) for a,b in q],'#b789cb',max(1,r*.35))
        for k,side in ((.38,-1),(.62,1),(.82,-1)):
            y=length*k; xx=min(q,key=lambda p:abs(p[1]-y))[0]; ux=xx+side*rng.uniform(13,27);uy=y+rng.uniform(13,27)
            c.line(curve([(xx,y),(ux-side*7,y+5),(ux,uy)]),'#aa80b9',2)
            c.disk((ux,uy),3,'#dca3cf',None)
        star(c,x+dx,length+6,6+(j%3)*1.5,GOLD)


def cave_tile(size,roof_tile=False):
    c=Canvas(size);w,h=size;rng=Random(71 if roof_tile else 72)
    c.poly([(0,0),(w,0),(w,h),(0,h)],'#59416f',None)
    for j,col in enumerate(('#976fac','#76538d','#62457f','#8b639b')):
        y=8+j*h*.21; line=[(x,y+3*sin(x*2*pi/w+j)) for x in range(0,w+1,8)]
        c.poly(line+[(w,h),(0,h)],col,None)
    for i in range(45):
        x=rng.uniform(6,w-8);y=rng.uniform(12,h-7);c.line([(x,y),(x+3,y-1),(x+6,y+1)],'#b292c1',.8)
    c.line([(0,2),(w,2)],'#d0a9cd',2.6)
    im=c.finish()
    if roof_tile: im=im.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    return (im,)


def ledge(c):
    w,h=c.size
    pts=[(9,9),(w-9,9),(w-15,22),(w-27,28),(w*.74,33),(w*.51,27),(w*.34,36),(w*.16,27),(15,22)]
    c.poly(pts,'#76518e',INK,1.4);c.line([(10,9),(w-10,9)],'#d3b0df',3)
    c.line(curve([(15,17),(w*.25,19),(w*.53,17),(w*.74,22),(w-17,16)]),'#b187c2',2)
    for x in (w*.23,w*.53,w*.78):star(c,x,22,3.5,'#d9a5c8')


GROUPS=(
    *((f'flower_tree_{i}',(420,480),partial(flowering_tree,variant=i),'plant') for i in range(3)),
    *((f'flower_bank_{i}',(420,135),partial(flower_bank,variant=i),'plant') for i in range(2)),
    *((f'spires_{i}',(860,470),partial(spires,variant=i),'stone') for i in range(2)),
    *((f'garland_{i}',(480,200),partial(garland,variant=i),'cloth') for i in range(2)),
    *((f'fungi_{i}',(740,430),partial(fungi,variant=i),'plant') for i in range(2)),
    *((f'desert_spires_{i}',(920,430),partial(desert_spires,variant=i),'stone') for i in range(2)),
    *((f'desert_bloom_{i}',(380,260),partial(desert_bloom,variant=i),'plant') for i in range(2)),
    *((f'crystals_{i}',(320,135),partial(crystal_bed,variant=i),'stone') for i in range(2)),
    *((f'comet_{i}',(780,200),partial(comet,variant=i),'air') for i in range(2)),
    *((f'cloud_turrets_{i}',(860,440),partial(cloud_turrets,variant=i),'air') for i in range(2)),
    *((f'cave_relief_{i}',(900,540),partial(cave_relief,variant=i),'stone') for i in range(2)),
    *((f'cave_crown_{i}',(670,230),partial(cave_crown,variant=i),'stone') for i in range(2)),
    *((f'cave_roots_{i}',(480,220),partial(cave_roots,variant=i),'plant') for i in range(2)),
    ('cave_ledge',(250,52),ledge,'stone'),
)
ART={'magical_maximal_'+n:flat_art(size,fn,material) for n,size,fn,material in GROUPS}
for n,roof_tile in [('cave_floor',False),('cave_roof',True)]:
    ART['magical_maximal_'+n]=PropArt((256,64),partial(cave_tile,(256,64),roof_tile),'stone')
TARGETS=targets(ART)
