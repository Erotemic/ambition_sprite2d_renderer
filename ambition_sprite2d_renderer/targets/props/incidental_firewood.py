"""Split billets and rough cut rounds. Each stick is a separate painted part."""
from functools import partial
from math import cos, sin, tau
from random import Random

from ._incidental_prop_art import PropArt, targets
from ._incidental_batch3_art import INK, cubic, line, light, dark, part


def wood(c,length,r,seed,*,split=False,bark='#78513a'):
    rng=Random(seed); L=length/2; end=L-r*.25; ex=r*.55
    tan='#d0a16c'; pale='#e4bc83'; core='#ab7549'
    # Uneven bark is continuous with the end grain. No rectangular log cards.
    steps=11
    top=[(-L+(end+L)*i/steps,-r*(.82+rng.uniform(-.075,.075))) for i in range(steps+1)]
    bottom=[(-L+(end+L)*i/steps,r*(.86+rng.uniform(-.09,.09))) for i in range(steps,-1,-1)]
    if split:
        top=[(x,y*.75) for x,y in top]
    hull=top+bottom
    c.poly(hull,bark,INK,1.05)
    c.poly([(x,y*.62) for x,y in top]+[(x,y*.18) for x,y in reversed(top)],light(bark,.26),None)
    # Several interrupted longitudinal bark ridges follow the cut axis.
    for j in range(4):
        y=-r*.46+j*r*.38
        x=-L+rng.uniform(0,4)
        while x<end-2:
            x2=min(end-1,x+rng.uniform(5,13))
            pts=[(x,y),(x+(x2-x)*.36,y+rng.uniform(-.7,.7)),(x2,y+rng.uniform(-.45,.45))]
            c.line(pts,dark(bark,.34),.85)
            c.line([(a,b-.7) for a,b in pts],light(bark,.23),.5)
            x=x2+rng.uniform(1,4)
    if split:
        # Pale axial cleft and a triangular end, not a square block.
        ridge=[(x,-r*.12+.35*sin(x*.24)) for x,y in reversed(top)]
        c.poly(top+ridge,tan,INK,.75)
        c.line([(x,y+.7) for x,y in top],pale,.9)
        for j in range(3):
            yy=-r*.48+j*r*.13
            line(c,[(-L+2,yy),(0,yy+.4),(end-1,yy-.25)],core,.63)
        face=[(end-ex*.55,-r*.73),(end+ex*.95,-r*.05),(end+ex*.60,r*.74),(end-ex*.42,r*.78),(end-ex*.68,r*.06)]
        c.poly(face,pale,INK,.95)
        c.poly([(end-ex*.38,-r*.56),(end+ex*.68,-r*.02),(end+ex*.37,r*.51),(end-ex*.30,r*.53)],tan,None)
        for k in (.35,.65):
            c.line([(end-ex*.45,-r*k),(end+ex*.48,-r*k*.12),(end+ex*.15,r*k*.72),(end-ex*.28,r*k*.62)],core,.65)
        c.line([(end-ex*.35,r*.73),(end-ex*.18,r*.07),(end+ex*.06,-r*.08)],'#82573b',.75)
    else:
        face=[(end+ex*cos(i*tau/40)*(1+.10*sin(i*tau/8)),r*sin(i*tau/40)*(1+.06*cos(i*tau/10))) for i in range(40)]
        c.poly(face,dark(bark,.22),INK,1)
        c.oval((end-.2,-.1),ex*.78,r*.81,pale,'#966440',.65)
        for k in (.32,.53,.76):
            pts=[(end-.4+ex*k*cos(i*tau/38)*(1+.09*sin(i*tau/9)), -.5+r*k*sin(i*tau/38)*(1+.07*cos(i*tau/7))) for i in range(39)]
            c.line(pts,core,.66)
        c.line([(end+ex*.62,r*.34),(end+ex*.12,r*.12),(end-.3,-.4)],'#875738',.8)
        c.line([(end-ex*.47,-r*.49),(end-ex*.20,-r*.70)],'#f0c992',.85)


def logs(size,placements):
    return tuple(part(size,(x,y),a,wood,L,r,seed,split=split,bark=bark)
                 for x,y,a,L,r,seed,split,bark in placements)


def binding(c, height):
    # An independent twine binding around a bundle of sticks.
    pts=cubic((-1,-height/2),(-3,-height*.19),(-1,height*.24),(1,height/2))
    c.line(pts,'#59412e',2.5); c.line(pts,'#bc9a64',1.55)
    c.line([(x-.35,y-.3) for x,y in pts],'#dfc28d',.55)
    c.oval((-.8,2.5),2.2,1.55,'#bc9a64','#59412e',.7,angle=28)
    c.line(cubic((-.8,3),(-3,5),(-5,5.5),(-5.5,8)),'#ac8856',1.2)
    c.line(cubic((.6,3),(3,5),(2,7),(4,8.5)),'#b89a65',1.15)


def kindling(size):
    return logs(size,[(38,45,1,55,5,301,True,'#805c42'),
                      (39,38,-5,49,4.6,302,False,'#72513a'),
                      (42,31,8,49,5,303,True,'#896044'),
                      (34,25,-11,43,4,304,True,'#74513b'),
                      (38,20,3,35,3.8,305,False,'#956b49')])+ (
        part(size,(26,33),-4,binding,30),
        part(size,(49,33),3,binding,29),
    )


def split_stack(size):
    return logs(size,[(34,41,-4,49,10,311,True,'#6d503e'),
                      (49,34,4,48,9,312,True,'#8b6548'),
                      (40,21,-4,57,10,313,True,'#79533a'),
                      (43,45,7,45,7.7,314,True,'#8d6041')])


def rounds(size):
    return logs(size,[(25,36,-9,23,11,321,False,'#74563e'),
                      (47,37,7,27,10.6,322,False,'#8b6043'),
                      (36,20,-12,26,10.4,323,False,'#75543c')])


def camp(size):
    return logs(size,[(40,43,7,56,10,331,True,'#76523a'),
                      (43,32,-10,59,8.5,332,False,'#79583e'),
                      (29,25,29,43,7.2,333,True,'#916348'),
                      (50,23,-24,37,6.8,334,False,'#664a38')])


SPECS={
 'incidental_kindling_bundle':((82,54),kindling),
 'incidental_split_log_stack':((86,58),split_stack),
 'incidental_chopped_rounds':((74,54),rounds),
 'incidental_camp_firewood_pile':((86,60),camp),
}
ART={name:PropArt(size,partial(paint,size),'wood',True) for name,(size,paint) in SPECS.items()}
TARGETS=targets(ART)
