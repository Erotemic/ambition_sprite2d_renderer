"""Magic Dimension close scenery: lush botanical and mineral elevations.

Every shape is a frontal XY card. Low plants attach to the near ground bank;
upper foliage attaches to its own branch or the cave ceiling. No baked depth,
animated creatures, false doors, or standalone mushroom decorations.
"""
from functools import partial
from math import cos, sin, pi, hypot
from random import Random

from ._flat_scenery_art import flat_art
from ._incidental_prop_art import targets
from ._scenery_surface_art import curve, tint
from .magical_landscape_layers import star

INK = '#463966'
GOLD = '#ffd579'
LIGHT = '#fff3d7'
GREEN = ('#245f65', '#398e88', '#6ab9a2', '#c2dda1')
FLOWERS = ('#d557a0', '#f1a5cd', '#f4c55e', '#9b7ad7', '#f3e0ef')


def blade(c, root, tip, width, color, curl=0.0):
    """A tapered curved leaf with its vein connected to its stem."""
    x,y=root; tx,ty=tip; dx=tx-x;dy=ty-y; n=max(1,hypot(dx,dy)); nx=-dy/n;ny=dx/n
    middle=[(x+dx*t+nx*curl*sin(pi*t), y+dy*t+ny*curl*sin(pi*t)) for t in [i/24 for i in range(25)]]
    left=[]; right=[]
    for i,(u,v) in enumerate(middle):
        a=width*sin(pi*i/24)**.88
        left.append((u+nx*a,v+ny*a));right.append((u-nx*a,v-ny*a))
    c.poly(left+right[::-1],color,tint(color,INK,.33),1.3)
    c.poly(middle+left[::-1],tint(color,LIGHT,.16),None)
    c.line(middle[:-3],tint(color,LIGHT,.40),1.1)
    for i in (7,12,17):
        c.line([middle[i],left[i+2]],tint(color,LIGHT,.23),.7)


def blossom(c,x,y,r,color,kind=0):
    """Large botanical blossom, drawn face-on rather than a cap and stalk."""
    count=(6,8,5)[kind%3]
    for i in range(count):
        a=2*pi*i/count-pi/2
        pts=[]
        for j in range(33):
            b=j*2*pi/32
            u=r*(.56+.44*cos(b));v=r*.32*sin(b)
            pts.append((x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a)))
        c.poly(pts,color,tint(color,INK,.36),1.3)
        c.line([(x+r*.34*cos(a),y+r*.34*sin(a)),(x+r*.76*cos(a),y+r*.76*sin(a))],tint(color,LIGHT,.4),1.4)
    c.disk((x,y),r*.31,GOLD,tint(color,INK,.55),1.3)
    for i in range(count):
        a=2*pi*i/count
        c.disk((x+r*.18*cos(a),y+r*.18*sin(a)),max(1,r*.044),'#9e5e68',None)
    c.disk((x-r*.08,y-r*.07),r*.08,LIGHT,None)


def garden_bed(c,variant):
    w,h=c.size;rng=Random(6101+variant);base=h-18
    # Dense leaves of different shapes, some long and some almost round.
    for j in range(17):
        x=48+(w-96)*j/16; height=rng.uniform(h*.20,h*.47)
        dx=rng.uniform(-36,36)
        blade(c,(x,base),(x+dx,base-height),rng.uniform(7,17),GREEN[j%3],rng.uniform(-13,13))
    for j in range(9):
        x=48+(w-96)*j/8; r=rng.uniform(18,30)
        height=rng.uniform(h*.43,h*.77); dx=rng.uniform(-15,15);y=base-height
        c.line(curve([(x,base),(x+dx*.1,base-height*.48),(x+dx,y)]),GREEN[0],4.5)
        c.line(curve([(x-1,base-4),(x+dx*.1-1,base-height*.48),(x+dx-1,y+4)]),GREEN[2],1.2)
        for side,u in ((-1,.35),(1,.55)):
            q=(x+dx*u,base-height*u);tip=(q[0]+side*rng.uniform(18,35),q[1]-rng.uniform(11,22))
            blade(c,q,tip,8,GREEN[(j+variant)%3+1],side*3)
        blossom(c,x+dx,y,r,FLOWERS[(j+2*variant)%len(FLOWERS)],j%3)
    for j in range(13):
        x=28+(w-56)*j/12
        blade(c,(x,base),(x+rng.uniform(-15,15),base-rng.uniform(19,46)),rng.uniform(5,11),GREEN[(j+1)%4],rng.uniform(-5,5))


def branch_tree(c,variant):
    """Tree canopy supported by one narrow foreground trunk, not floating garlands."""
    w,h=c.size;rng=Random(6203+variant);base=h-14; x=w*.29
    bark='#735071' if not variant else '#62486d'
    trunk=curve([(x-32,base),(x-17,base-71),(x-18,base-200),(x-28,base-340),
                 (x-3,base-420),(x+20,base-394),(x+15,base-300),(x+29,base-174),
                 (x+17,base-68),(x+42,base)],closed=False)
    c.poly(trunk,bark,INK,2)
    c.line(curve([(x-4,base-13),(x-5,base-132),(x-9,base-258),(x+4,base-390)]),'#b27c97',3)
    for k,(dx,dy) in enumerate(((-80,-382),(65,-440),(164,-424),(245,-355))):
        start=(x,base-280-k*16);end=(x+dx,base+dy)
        pts=curve([start,(x+dx*.38,base-326-k*12),(x+dx*.74,base+dy+26),end])
        c.line(pts,INK,17-k*2);c.line(pts,bark,13-k*2)
        c.line(pts,'#bc8ca3',1.8)
    # Irregular clusters with a clear negative-space opening below the bough.
    colors=('#397f82','#4fa9a0','#80c6ad') if variant else ('#ab528f','#d66ea6','#edadd0')
    for k,(dx,dy,rx,ry) in enumerate(((-65,-397,66,49),(8,-469,83,62),(91,-467,92,63),(177,-432,97,64),(246,-375,83,57),(103,-386,92,50))):
        cx=x+dx;cy=base+dy
        outline=[(cx+rx*cos(a)*(1+.07*sin(a*6+k)),cy+ry*sin(a)*(1+.065*cos(a*7-k))) for a in [i*2*pi/64 for i in range(64)]]
        c.poly(outline,colors[k%3],tint(colors[0],INK,.32),1.2)
        for j in range(14):
            a=rng.uniform(0,2*pi);s=rng.uniform(.12,.72);xx=cx+rx*cos(a)*s;yy=cy+ry*sin(a)*s
            if j%3==0:
                blossom(c,xx,yy,rng.uniform(7,11),FLOWERS[(j+k+variant)%5],k%3)
            else:
                blade(c,(xx,yy),(xx+rng.uniform(-11,11),yy-rng.uniform(9,17)),rng.uniform(3,5),colors[2],1)
    for j in range(10):
        xx=x+rng.uniform(-32,36);yy=base-rng.uniform(23,80)
        blade(c,(x,base-6),(xx,yy),rng.uniform(4,9),GREEN[j%3],3)


def iris_bank(c,variant):
    w,h=c.size;rng=Random(6300+variant);base=h-15
    # Strong sword-leaf fans and three broad flowers read as a wetland.
    for j in range(5):
        x=62+j*(w-124)/4
        for i in range(7):
            u=(i-3)/3;ht=rng.uniform(h*.40,h*.83)*(1-.24*abs(u))
            blade(c,(x,base),(x+u*44,base-ht),rng.uniform(6,13),GREEN[(i+j)%4],u*13)
        if j%2==variant%2:
            yy=base-rng.uniform(h*.58,h*.78)
            c.line(curve([(x,base),(x-5,yy+44),(x,yy)]),GREEN[0],4.5)
            for side in (-1,1):
                c.oval((x+side*15,yy+5),20,12,'#a872d3','#554371',1.5,angle=side*28)
                c.oval((x+side*8,yy-13),11,20,'#d5a3e9','#72548d',1.5,angle=side*18)
                c.line([(x,yy+7),(x+side*19,yy+6)],'#f8cf77',2)
            c.disk((x,yy),5.5,GOLD,None)


def fern_fan(c,variant):
    w,h=c.size;rng=Random(6403+variant);base=h-14
    for i,(x,ht) in enumerate(((w*.24,h*.70),(w*.49,h*.86),(w*.76,h*.64))):
        for j in range(5):
            dx=(j-2)*w*.083; y=base-ht*(1-.13*abs(j-2));q=curve([(x,base),(x+dx*.26,base-ht*.48),(x+dx*.7,y+ht*.16),(x+dx,y)])
            c.line(q,GREEN[0],3.5)
            for k in range(1,7):
                u=k/8;xx,yy=q[min(len(q)-1,int(u*(len(q)-1)))];length=(1-u)*24+6
                for side in (-1,1):
                    blade(c,(xx,yy),(xx+side*length,yy-length*.65),max(2,length*.22),GREEN[(j+k+variant)%4],side*3)


def desert_agave(c,variant):
    w,h=c.size;rng=Random(6500+variant);base=h-16
    for j,x in enumerate((w*.23,w*.53,w*.78)):
        height=h*(.47+j%2*.25)
        for i in range(9):
            u=(i-4)/4;dx=u*w*.19;ht=height*(1-.65*abs(u))*rng.uniform(.82,1.12)
            blade(c,(x,base),(x+dx,base-ht),rng.uniform(5,12),('#388d89','#57b6af','#8ecbbb','#da9dc7')[(i+variant)%4],u*15)
        if (j+variant)%2==0:
            top=base-h*.81
            c.line(curve([(x,base),(x+4,base-h*.45),(x,top)]),'#346f74',5)
            for i in range(4):
                yy=top+i*15;side=1 if i%2 else -1;xx=x+side*(12+i*3)
                c.line([(x,yy+6),(xx,yy)],'#346f74',2.2)
                blossom(c,xx,yy,10,FLOWERS[(i+2+variant)%5],1)


def strata(c,variant):
    """Tapered, eroded sandstone silhouettes; no mushroom-like caps."""
    w,h=c.size;base=h-12
    profiles=[[(.04,.94),(.13,.72),(.21,.65),(.27,.36),(.35,.24),(.43,.30),(.50,.13),(.58,.20),(.66,.51),(.74,.45),(.82,.69),(.90,.78),(.96,.94)],
              [(.04,.94),(.15,.83),(.21,.61),(.32,.52),(.39,.21),(.47,.14),(.56,.29),(.64,.36),(.73,.29),(.81,.51),(.87,.72),(.96,.94)]]
    crest=curve([(14+u*(w-28),12+v*(h-32)) for u,v in profiles[variant]])
    c.poly(crest+[(crest[-1][0],base),(crest[0][0],base)],'#b36b90','#83516f',1.8)
    for frac,col in ((.08,'#d48ba0'),(.20,'#f5c09d'),(.28,'#b974a1'),(.43,'#d99caa'),(.57,'#e8ad9d'),(.69,'#b36b91'),(.82,'#d8a0aa')):
        line=[(x,y+(base-y)*(frac+.025*sin(x*.035+frac*9))) for x,y in crest]
        c.poly(line+[(line[-1][0],base),(line[0][0],base)],col,None)
    c.line(crest,'#f0bfae',2)
    rng=Random(6600+variant)
    for i in range(32):
        x=rng.uniform(w*.18,w*.82);y0=min(crest,key=lambda p:abs(p[0]-x))[1];y=rng.uniform(y0+3,base-3)
        c.line([(x,y),(x+4,y+1),(x+7,y)],'#f1c3ae',.9)


def cloud_scroll(c,variant):
    w,h=c.size
    # Rounded silhouette with open curls and an irregular tapered lower edge.
    knots=[(.04,.76),(.10,.57),(.20,.58),(.25,.36),(.35,.28),(.42,.40),(.51,.20),(.61,.15),(.70,.39),(.80,.34),(.93,.53),(.96,.70),(.86,.83),(.66,.89),(.47,.80),(.26,.92),(.10,.88)]
    if variant: knots=[(1-u,v) for u,v in knots]
    pts=curve([(u*w,v*h) for u,v in knots],closed=True)
    c.poly(pts,'#b291d0','#9579bc',1.4)
    for x,y,rx,ry in ((.18,.66,.13,.15),(.34,.55,.16,.24),(.55,.43,.18,.23),(.72,.57,.18,.19),(.85,.64,.10,.12)):
        if variant:x=1-x
        c.oval((x*w,y*h),rx*w,ry*h,'#e7c7ed',None)
        c.oval(((x-.025)*w,(y-.04)*h),rx*w*.82,ry*h*.75,'#fdf0ec',None)
    for i,(x,y,r) in enumerate(((.28,.59,.075),(.55,.45,.096),(.77,.62,.063))):
        if variant:x=1-x
        pts=[(x*w+cos(t)*r*w*(1-j/90),y*h+sin(t)*r*w*.58*(1-j/90)) for j,t in enumerate([i*.13+k*2*pi/70 for k in range(65)])]
        c.line(pts,'#c3a2d9',2)


def mineral_fan(c,variant):
    w,h=c.size;rng=Random(6700+variant);base=h-14
    for j in range(11):
        x=48+(w-96)*j/10;ht=rng.uniform(h*.27,h*.79);width=rng.uniform(8,19);dx=rng.uniform(-20,20)
        col=('#8159bb','#b478ca','#4ca5b2','#dc96bc')[(j+variant)%4]
        q=[(x-width,base),(x-width+dx*.8,base-ht*.72),(x+dx,base-ht),(x+width+dx*.9,base-ht*.67),(x+width,base)]
        c.poly(q,col,'#49315e',1.6)
        c.poly([q[0],q[1],q[2],(x+dx*.45,base-ht*.57),(x+1,base)],tint(col,LIGHT,.43),None)
        c.line([q[2],(x+dx*.45,base-ht*.57),(x+1,base-2)],tint(col,LIGHT,.67),1.3)
        for i in range(2):
            yy=base-ht*(.27+.19*i);xx=x+dx*(base-yy)/ht
            c.line([(xx-3,yy),(xx+4,yy-3)],tint(col,LIGHT,.57),1)


def hanging_roots(c,variant):
    w,h=c.size;rng=Random(6800+variant)
    rock=curve([(18,17),(w*.17,19),(w*.30,28),(w*.44,18),(w*.59,34),(w*.75,24),(w-18,17)])
    bottom=curve([(18,35),(w*.20,45),(w*.34,49),(w*.50,37),(w*.62,59),(w*.78,42),(w-18,35)])
    c.poly(rock+bottom[::-1],'#3d294e','#76528b',1.5)
    for j in range(8):
        x=36+(w-72)*j/7;length=rng.uniform(h*.44,h*.87);dx=rng.uniform(-23,23);top=36
        q=curve([(x,top),(x-dx*.15,length*.38),(x+dx*.5,length*.67),(x+dx,length)])
        c.line(q,'#362748',8 if j%2 else 12);c.line(q,'#795291',4 if j%2 else 6)
        c.line([(a-1,b) for a,b in q],'#ae80bb',1.4)
        for k in (1,2,3):
            u=.23*k;xx,yy=q[min(len(q)-1,int(u*(len(q)-1)))]; side=(-1 if k%2 else 1);tx=xx+side*rng.uniform(13,26);ty=yy+rng.uniform(13,30)
            c.line(curve([(xx,yy),(xx+side*7,yy+8),(tx,ty)]),'#78518c',2.5)
            c.disk((tx,ty),3,'#d3a4cb',None)
        if (j+variant)%2==0:
            c.line([(x+dx,length),(x+dx,length+9)],'#b185c8',1.8)
            star(c,x+dx,length+14,6,GOLD,'#a279a1')


def cave_outcrop(c,variant):
    """Low, angular layered cave stone, distinct from the desert sandstone."""
    w,h=c.size;base=h-12;rng=Random(6850+variant)
    profiles=[[(.06,.91),(.15,.74),(.22,.51),(.31,.62),(.39,.32),(.47,.21),(.58,.49),(.67,.39),(.78,.65),(.90,.80),(.95,.91)],
              [(.05,.91),(.15,.79),(.26,.59),(.34,.36),(.47,.47),(.57,.23),(.63,.38),(.75,.52),(.83,.74),(.94,.91)]]
    ridge=[(w*u,10+v*(h-30)) for u,v in profiles[variant]]
    c.poly(ridge+[(ridge[-1][0],base),(ridge[0][0],base)],'#584068','#3d2b50',1.5)
    for frac,col in ((.13,'#76578d'),(.30,'#a176ac'),(.41,'#624777'),(.58,'#8d669b'),(.76,'#4e395f')):
        line=[(x,y+(base-y)*(frac+.03*sin(x*.12+frac*7))) for x,y in ridge]
        c.poly(line+[(ridge[-1][0],base),(ridge[0][0],base)],col,None)
    c.line(ridge,'#ae88bd',2)
    for i in range(5):
        x=w*(.26+i*.12);y0=min(ridge,key=lambda p:abs(p[0]-x))[1]
        y=y0+rng.uniform(.20,.43)*(base-y0)
        c.line([(x-7,y),(x+2,y+6),(x-1,y+15)],'#423251',1.5)
        c.line([(x-5,y-1),(x+3,y+5)],'#b493be',.8)
    for x,y in ((w*.39,h*.62),(w*.67,h*.71)):
        c.disk((x,y),5,'#a19ad5','#6b538a',1)
        star(c,x,y,2.8,'#e6c8d5')


def dell_step(c,variant):
    """Piers of stacked rock, moss on their ledges. The flat tops match the
    room's 60/72 unit ledges; no course is wider than the one under it, so
    that no pier has a cap on a stalk."""
    w,h=c.size;base=h-10;span=60 if variant==0 else 72;cx=w/2;top=10
    rng=Random(6900+variant);n=4 if variant==0 else 6
    ys=[top+(base-top)*((i/n)**.94) for i in range(n+1)]
    tones=('#a79cc0','#9a93b8','#b1a3c2','#9490b4','#a99bbd','#9d97ba')
    grow=(w-16-span)/2-1
    for i in reversed(range(n)):
        y0,y1=ys[i],ys[i+1];half=span/2+grow*((i+.4)/n if i else 0);foot=min(half+2.5,span/2+grow)
        dx=0 if i in (0,n-1) else rng.uniform(-1.5,1.5)
        l,r=cx-half+dx,cx+half+dx;col=tones[(i+variant)%6]
        pts=[(l+(0 if i==0 else 3),y0),(r-(0 if i==0 else 3),y0),(r+1,y0+(y1-y0)*.3),(cx+foot+dx,y1-4),(cx+foot+dx-4,y1+1),(cx-foot+dx+5,y1+1),(cx-foot+dx,y1-5),(l-1,y0+(y1-y0)*.35)]
        c.poly(pts,col,'#5d5680',1.5)
        # The lit face, a chipped seam down it, and the shade at its foot.
        c.poly([(l+3,y0+2),(cx+rng.uniform(4,12),y0+2),(cx+rng.uniform(-4,5),y1-5),(l+4,y1-6)],tint(col,LIGHT,.30),None)
        c.poly([(cx-foot+dx+5,y1),(cx+foot+dx-4,y1),(cx+foot+dx-1,y1-5),(cx-foot+dx+2,y1-4)],'#756c98',None)
        for _ in range(2):
            x=rng.uniform(l+10,r-12);y=rng.uniform(y0+9,max(y0+10,y1-11))
            c.line([(x,y),(x+4,y+3),(x+3,y+7)],'#776e9b',1.2)
            c.line([(x+7,y+1),(x+11,y+1)],tint(col,LIGHT,.55),1.1)
    # Moss hangs from each ledge, longest at the walk.
    for i in range(n):
        y=ys[i];half=span/2+grow*((i+.4)/n if i else 0)-1
        ends=(-half,half) if i==0 else ((-half,-half*.35) if i%2 else (half*.3,half))
        a,b=cx+ends[0],cx+ends[1];m=max(3,int((b-a)/7))
        hang=[(a+(b-a)*k/m,y+(3 if k%2 else rng.uniform(6,11 if i==0 else 8))) for k in range(m+1)]
        c.poly([(a,y),(b,y)]+hang[::-1],'#5da58b',None)
        c.line([(a,y+.6),(b,y+.6)],'#c9ecb4',2.4)
    for i,side in ((1,-1),(2,1),(n-1,-1)):
        x=cx+side*(span/2+grow*(i+.4)/n-9);y=ys[i]
        for k,(dx,dy) in enumerate(((-5,-5),(1,-9),(6,-4))):
            c.line([(x+dx*.4,y+1),(x+dx,y+dy)],'#4f967f',1.3)
            blossom(c,x+dx,y+dy,3.6,FLOWERS[(i+k+variant)%5],1)


GROUPS=(
    *((f'garden_bed_{i}',(450,250),partial(garden_bed,variant=i),'plant') for i in range(2)),
    *((f'branch_tree_{i}',(520,590),partial(branch_tree,variant=i),'plant') for i in range(2)),
    *((f'iris_bank_{i}',(380,310),partial(iris_bank,variant=i),'plant') for i in range(2)),
    *((f'fern_fan_{i}',(330,230),partial(fern_fan,variant=i),'plant') for i in range(2)),
    *((f'desert_agave_{i}',(370,320),partial(desert_agave,variant=i),'plant') for i in range(2)),
    *((f'strata_{i}',(640,390),partial(strata,variant=i),'stone') for i in range(2)),
    *((f'cloud_scroll_{i}',(650,250),partial(cloud_scroll,variant=i),'air') for i in range(2)),
    *((f'mineral_fan_{i}',(350,190),partial(mineral_fan,variant=i),'stone') for i in range(2)),
    *((f'hanging_roots_{i}',(360,220),partial(hanging_roots,variant=i),'plant') for i in range(2)),
    *((f'cave_outcrop_{i}',(340,180),partial(cave_outcrop,variant=i),'stone') for i in range(2)),
    ('dell_step_low',(96,164),partial(dell_step,variant=0),'stone'),
    ('dell_step_tall',(108,254),partial(dell_step,variant=1),'stone'),
)
ART={'magical_near_'+name:flat_art(size,painter,material) for name,size,painter,material in GROUPS}
TARGETS=targets(ART)
