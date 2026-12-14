"""Front elevations of Western rock formations and their walking ledges."""
from functools import partial
from math import sin, pi
from random import Random

from PIL import ImageFilter

from ...authoring.common_draw import Canvas
from ._flat_scenery_art import flat_art
from ._incidental_prop_art import targets
from ._scenery_surface_art import clipped, contour_mask

# The profile defines the upper edge. Horizontal segments are ledge candidates.
# All layers use the height above the base, not the height below each summit.
PROFILES = {
    'stair_mesa': ((880, 720), (
        (12,665),(48,649),(85,612),(121,585),(152,535),(166,514),
        (262,514),(277,507),(289,482),(281,466),(295,451),(303,403),
        (398,403),(420,395),(432,366),(421,346),(436,328),(445,307),
        (530,307),(541,300),(555,272),(548,258),(561,236),(576,201),
        (589,188),(612,183),(706,183),(727,188),(745,184),(757,199),
        (760,245),(748,257),(759,292),(778,321),(776,371),(786,396),
        (809,424),(816,472),(836,505),(847,571),(868,665))),
    'split_butte': ((480, 720), (
        (12,665),(50,642),(84,601),(91,568),(108,538),(133,515),
        (143,465),(157,454),(173,418),(163,397),(180,381),(184,342),
        (193,320),(187,300),(199,285),(201,233),(212,210),(205,196),
        (220,174),(237,166),(302,166),(317,172),(324,187),(314,208),
        (325,250),(319,279),(340,315),(333,357),(350,381),(342,402),
        (360,431),(382,431),(392,445),(399,493),(417,523),(431,574),
        (443,619),(468,665))),
    'rim_mesa': ((980, 880), (
        (12,826),(44,814),(83,784),(110,736),(128,713),(151,654),
        (217,654),(233,646),(242,610),(232,589),(248,568),(266,528),
        (359,528),(372,514),(391,480),(380,458),(395,440),(410,405),
        (523,405),(541,391),(553,350),(543,332),(562,315),(568,266),
        (590,235),(582,213),(603,185),(621,158),(639,151),(754,151),
        (771,157),(788,150),(845,150),(868,163),(882,188),(875,207),
        (889,233),(885,275),(900,305),(894,337),(916,373),(919,429),
        (933,469),(928,508),(945,561),(949,650),(968,826))),
    'arch_mesa': ((760, 620), (
        (12,568),(45,554),(82,517),(112,471),(137,411),(153,363),
        (174,331),(188,285),(178,262),(194,242),(206,209),(240,188),
        (286,181),(391,181),(414,188),(465,183),(490,194),(516,223),
        (524,254),(541,273),(550,309),(572,346),(582,394),(613,435),
        (631,476),(676,516),(706,554),(748,568))),
    'escarpment': ((1380, 780), (
        (12,727),(68,707),(119,658),(154,590),(179,557),(203,481),
        (239,448),(252,380),(287,344),(300,268),(336,238),(342,174),
        (371,155),(405,148),(469,148),(489,139),(552,142),(614,137),
        (690,144),(731,136),(797,143),(858,142),(895,151),(937,145),
        (975,158),(983,185),(1005,214),(998,256),(1020,280),(1043,340),
        (1118,340),(1135,355),(1142,398),(1163,441),(1219,441),
        (1242,479),(1252,532),(1284,572),(1294,624),(1336,683),(1368,727))),
    'hoodoo_ridge': ((920, 740), (
        (12,690),(51,662),(72,611),(97,568),(113,488),(126,470),
        (133,399),(142,384),(136,363),(151,335),(183,330),(200,344),
        (189,374),(177,389),(184,458),(200,503),(225,526),(248,486),
        (257,378),(269,346),(265,284),(277,267),(265,241),(279,219),
        (314,213),(329,228),(326,253),(307,271),(315,333),(303,381),
        (321,469),(353,514),(395,545),(427,482),(449,422),(459,344),
        (473,309),(467,254),(482,229),(472,207),(490,181),(521,179),
        (539,195),(542,215),(524,237),(526,286),(513,324),(531,379),
        (552,462),(585,515),(613,490),(621,438),(646,402),(649,347),
        (639,324),(652,303),(687,301),(704,315),(695,339),(681,355),
        (690,412),(708,460),(750,487),(768,551),(796,581),(825,639),(908,690))),
    'basin_fill': ((1500, 400), (
        (12,180),(72,174),(133,159),(200,164),(272,148),(345,151),
        (418,167),(495,192),(564,184),(640,167),(715,171),(794,157),
        (869,149),(948,162),(1020,179),(1090,183),(1173,159),
        (1240,147),(1305,153),(1384,170),(1488,177))),
    'low_bench': ((560, 400), (
        (12,352),(43,338),(77,309),(101,260),(115,227),(142,211),
        (228,211),(246,204),(261,175),(255,158),(270,139),(293,123),
        (414,123),(435,132),(446,160),(438,181),(461,225),(477,252),
        (488,294),(515,330),(548,352))),
}

# Major beds of sandstone and siltstone. Heights are measured from the base.
BEDS = (
    (0, '#a55b40'), (25, '#bb7850'), (71, '#b66b47'),
    (114, '#904e3f'), (130, '#d59160'), (178, '#c68152'),
    (232, '#ae5e45'), (264, '#e1b17c'), (278, '#c58c5b'),
    (300, '#ab6147'), (361, '#c27a50'), (390, '#894a40'),
    (403, '#d59c69'), (427, '#e0b480'), (445, '#b9704c'),
    (510, '#a25943'), (545, '#d19360'), (592, '#bf7951'),
    (640, '#e4b786'), (659, '#bd8155'), (728, '#a45b42'),
    (762, '#d69c69'), (805, '#b47750'), (900, '#e2b581'),
)


def ledges(name):
    """Return the exact horizontal segments of the upper edge."""
    _, profile = PROFILES[name]
    return tuple((a, b, y) for (a, y), (b, v) in zip(profile, profile[1:])
                 if y == v and b-a >= 40)


# Independent one-way platform candidates on the face of each formation.
# Each triple is (left, right, height measured down from the canvas top).
# The rock below the lip tapers into the host cliff. These are not outer
# silhouette segments: the collision author can elect to make them traversable
# from below without turning the entire illustrated rock face into a solid.
FACE_SHELVES = {
    'stair_mesa': (
        (215, 356, 586), (416, 568, 607), (645, 795, 582),
        (350, 492, 488), (526, 682, 518), (655, 794, 465),
        (466, 599, 379), (629, 755, 353), (589, 731, 259),
    ),
    'rim_mesa': (
        (180, 312, 711), (361, 521, 747), (626, 784, 749),
        (286, 432, 601), (478, 621, 635), (730, 907, 636),
        (440, 584, 508), (601, 739, 530), (760, 894, 489),
        (550, 688, 386), (711, 873, 366), (630, 792, 279),
        (783, 866, 250),
    ),
    'arch_mesa': (
        (154, 240, 464), (506, 608, 469),
        (185, 282, 365), (482, 566, 362),
        (218, 342, 258), (390, 505, 248),
    ),
}


def face_shelves(name):
    """Return separately authored platform candidates on the cliff face."""
    return FACE_SHELVES.get(name, ())


def contour(name):
    """Return the solid silhouette, including the opening of the arch."""
    (w, h), profile = PROFILES[name]
    bottom = h-10
    if name != 'arch_mesa':
        return list(profile)+[(w-12,bottom),(12,bottom)]
    # The opening is part of the silhouette. There is no painted rear face.
    return list(profile)+[(w-12,bottom),(541,bottom),(526,554),(514,508),
        (492,470),(475,427),(457,387),(437,351),(409,327),(374,318),
        (342,322),(313,335),(291,362),(271,404),(251,446),(236,493),
        (222,552),(214,bottom),(12,bottom)]


def band_edge(w, y, phase):
    return [(9+(w-18)*i/96,
             y+2.6*sin(i*.09+phase)+1.9*sin(i*.24+phase*.7)
             +.7*sin(i*.81+phase)) for i in range(97)]


def band(c, w, top, bottom, color, phase):
    p=band_edge(w,top,phase)
    q=band_edge(w,bottom,phase+.45)
    c.poly(p+q[::-1],color,None)
    return p


def paint_basin(c, profile, rng):
    w,h=c.size; bottom=h-10
    shape=list(profile)+[(w-12,bottom),(12,bottom)]
    c.poly(shape,'#ad7d61',None)
    d=Canvas(c.size,super_scale=c.s)
    for j in range(7):
        pts=[(x,y+12+j*33+4*sin(i*.8+j)) for i,(x,y) in enumerate(profile)]
        d.poly(pts+[(x,y+9+j%3) for x,y in reversed(pts)],
               ('#b98968','#a57458','#c49773')[j%3],None)
    for _ in range(480):
        x=rng.uniform(13,w-13); y=rng.uniform(145,bottom-3)
        d.line([(x,y),(x+rng.uniform(2,9),y+.4)],'#a4775d',.8)
    clipped(c,d,contour_mask(c,shape))
    c.line(profile,'#c39775',1.7)


def paint_face_shelf(d, x0, x1, y, bottom, rng):
    """Front elevation of a resistant rock bed exposed by erosion."""
    width=x1-x0
    h=rng.uniform(21,49)
    # Different weathering profiles. Avoid regularly spaced triangular
    # brackets: resistant beds split into flakes, slabs, and eroded wedges.
    mode=rng.randrange(3)
    if mode==0:
        fractions=((1,0),(.99,.30),(.88,.43),(.85,.67),(.69,.74),
                   (.61,1),(.39,.91),(.32,.68),(.16,.57),(.05,.37),(0,.22))
    elif mode==1:
        fractions=((1,0),(.98,.23),(.90,.35),(.82,.52),(.58,.53),
                   (.44,.86),(.28,.98),(.19,.76),(.11,.48),(0,.28))
    else:
        fractions=((1,0),(.97,.26),(.82,.36),(.76,.61),(.61,.57),
                   (.48,.70),(.32,.61),(.19,.45),(.07,.48),(0,.30))
    apron=[(x0,y)]+[(x0+width*f,y+h*v) for f,v in fractions]
    # A short, broken contact shadow follows the irregular apron. Its
    # silhouette differs between shelves and is not a projected side face.
    underside=[(x,y0+min(9,3+6*sin(pi*i/(len(apron)-1))))
               for i,(x,y0) in enumerate(apron)]
    d.poly(apron+underside[::-1],'#89523c',None)
    m=contour_mask(d,apron)
    face=Canvas(d.size,super_scale=d.s)
    elevation=bottom-y
    palette=(('#c28a59','#e3b27a','#995a3e'),
             ('#b87a52','#d6a06d','#8d503b'),
             ('#c88c5d','#e4b781','#9d5c42'))
    stone,cap,deep=palette[(int(elevation/90)+mode)%len(palette)]
    face.poly(apron,stone,None)
    q=[(x0+width*i/20,y+6.5+2.1*sin(i*.77+mode)+1.1*sin(i*1.7)) for i in range(21)]
    face.poly([(x0,y),(x1,y)]+q[::-1],cap,None)
    face.line(q,deep,1.35)
    for k in (13,22,31,39):
        pts=[(x0+width*i/20,y+k+2.3*sin(i*.50+k)+.6*sin(i*1.7)) for i in range(21)]
        face.line(pts,deep if k in (13,31) else cap,1.2)
    for _ in range(25):
        x=rng.uniform(x0+3,x1-3); yy=rng.uniform(y+5,y+h)
        face.line([(x,yy),(x+rng.uniform(3,11),yy+.4)],
                  rng.choice((deep,cap,stone)),.8)
    for f in (.18,.49,.78):
        x=x0+f*width+rng.uniform(-6,6)
        face.line([(x,y+3),(x-2,y+9),(x+3,y+15),(x+1,y+23)],deep,1.05)
    clipped(d,face,m)
    d.line(apron[1:],'#955c40',1.0)
    d.line([(x0+1,y+.8),(x1-1,y+.8)],'#efbf85',1.4)


def paint_rock_recess(d, x, y, width, height):
    """A small dark weathered alcove, not a walkable cave declaration."""
    pts=[(x-width*.5,y),(x-width*.49,y-height*.4),(x-width*.40,y-height*.73),
        (x-width*.18,y-height*.92),(x+width*.06,y-height),
        (x+width*.30,y-height*.86),(x+width*.47,y-height*.57),
        (x+width*.50,y),(x+width*.15,y+2),(x-width*.18,y+1)]
    d.poly(pts,'#895139',None)
    inner=[(x+(a-x)*.83,y+(b-y)*.85) for a,b in pts]
    d.poly(inner,'#513c35',None)
    d.line(pts[1:8],'#c2895b',2.2)
    d.line([(x-width*.40,y+.8),(x+width*.41,y+.8)],'#d3a16f',1.4)


def paint(c,name):
    w,h=c.size; _,profile=PROFILES[name]; bottom=h-10
    rng=Random(1743+list(PROFILES).index(name)*101)
    if name=='basin_fill':
        paint_basin(c,profile,rng)
        return
    shape=contour(name); mask=contour_mask(c,shape)
    c.poly(shape,'#aa6246',None)
    d=Canvas(c.size,super_scale=c.s)
    # Continuous beds, with thin laminae and variations in bed thickness.
    for j,((low,col),(high,_)) in enumerate(zip(BEDS,BEDS[1:])):
        top=bottom-high; base=bottom-low
        if base<5 or top>bottom: continue
        pts=band(d,w,top,base,col,j*.39)
        d.line(pts,'#80473a',1.0 if j%3 else 1.8)
        d.line([(x,y+2.2) for x,y in pts],'#d4a175',.55)
        for k in range(max(1,int((high-low)/13))):
            y=top+5+k*12+rng.uniform(-2,2)
            if y>base-3: continue
            for _ in range(max(3,w//105)):
                x=rng.uniform(12,w-13); span=rng.uniform(12,86)
                p=[(x+span*i/8,y+1.1*sin(i*.65+j)+.7*sin(x*.02+i*.33)) for i in range(9)]
                d.line(p,rng.choice(('#986047','#d49b69','#bc8258')),rng.uniform(.6,1.25))
    # Broad mottling, not projected faces. Each patch has a feathered edge.
    wash=Canvas(c.size,super_scale=c.s)
    for _ in range(36):
        x=rng.uniform(12,w-12);y=rng.uniform(70,bottom)
        rx=rng.uniform(18,90);ry=rng.uniform(10,65)
        wash.oval((x,y),rx,ry,rng.choice(((100,56,44,22),(239,185,122,20),
                  (125,63,49,18),(226,137,82,16))),None,angle=rng.uniform(-15,15))
    wash.image=wash.image.filter(ImageFilter.GaussianBlur(8*c.s))
    d.image.alpha_composite(wash.image)
    # Broken crust at exposed ledges. Draw only the frontal rock below them.
    for x0,x1,y in ledges(name):
        pts=[(x0+(x1-x0)*i/12,y+5+1.4*sin(i*.9)) for i in range(13)]
        underside=[(x,y+8+rng.uniform(0,5)) for x,y in pts]
        d.poly(pts+underside[::-1],'#b97f52',None)
        d.line(pts,'#efc395',1.6)
        d.line(underside,'#92543d',1.4)
        for _ in range(max(1,int((x1-x0)/26))):
            x=rng.uniform(x0+5,x1-5)
            d.line([(x,y+4),(x-2,y+9),(x+2,y+14)],'#96563e',1.2)
    # Weathering follows softer beds and gullies. Transparent ink retains
    # the sediment layers beneath it. The edges do not depict side faces.
    shade=Canvas(c.size,super_scale=c.s)
    if name == 'arch_mesa':
        channels=[(.24,.63),(.79,.63),(.16,.80),(.87,.84)]
    elif name == 'split_butte':
        channels=[(.47,.32),(.67,.62),(.31,.67)]
    elif name == 'escarpment':
        channels=[(.34,.23),(.51,.33),(.66,.22),(.79,.53),(.87,.70)]
    elif name == 'hoodoo_ridge':
        channels=[(.17,.52),(.32,.38),(.56,.32),(.72,.55)]
    else:
        channels=[(.23,.68),(.43,.56),(.60,.43),(.76,.29),(.84,.57)]
    for j,(u,v) in enumerate(channels):
        x=w*u; y=bottom*v
        length=(bottom-y)*rng.uniform(.68,.94)
        drift=rng.uniform(-.065,.075)*w
        width=rng.uniform(14,29)
        pts=[]; left=[]; right=[]
        for i in range(25):
            t=i/24
            xx=x+drift*t+sin(t*9+j)*6+sin(t*21+j)*2.5
            yy=y+length*t
            r=width*(.15+.85*t)*sin(3.14159*t)**.34
            pts.append((xx,yy));left.append((xx-r,yy));right.append((xx+r,yy))
        shade.poly(left+right[::-1],(93,47,37,66),None)
        shade.line(pts,(99,52,41,82),2.8)
        shade.line([(a+width*.40,b) for a,b in pts[4:-4]],(242,180,120,44),4.5)
        # The channel splits into smaller surface cracks.
        for k in (9,15):
            a,b=pts[k]; d.line([(a,b),(a+width*.8,b+8),
                (a+width*1.2,b+23),(a+width*1.7,b+29)],'#93553d',1.3)
    shade.image=shade.image.filter(ImageFilter.GaussianBlur(2.2*c.s))
    d.image.alpha_composite(shade.image)
    # Weathered bedding forms short overhang shadows. They vary by location.
    for j,(e,_) in enumerate(BEDS[2:-2]):
        if bottom-e<30: continue
        y=bottom-e
        for k in range(3):
            x=rng.uniform(15,w-20); length=rng.uniform(w*.06,w*.19)
            pts=[(x+length*i/14,y+2.4*sin((x+length*i/14)*.036+j)+
                1.4*sin(i*.88+j)) for i in range(15)]
            dark=[(a,b+1+6*sin(3.14159*i/14)**.6) for i,(a,b) in enumerate(pts)]
            d.poly(pts+dark[::-1],'#9b5841',None)
            d.line(pts,'#e5b07c',1.25)
    # Short irregular fissures terminate inside a bed or branch at a joint.
    for _ in range(max(10,w//22)):
        x=rng.uniform(20,w-20); y=rng.uniform(125,bottom-40)
        length=rng.uniform(14,95); n=max(4,int(length/9))
        p=[(x,y)]
        for j in range(n):
            x+=rng.uniform(-6,6); y+=length/n
            p.append((x,y))
        d.line(p,'#784938',rng.uniform(.8,2))
        d.line([(x+1.8,y) for x,y in p],'#d79a69',.65)
        if rng.random()<.45:
            a,b=p[n//2]; d.line([(a,b),(a-7,b+9),(a-4,b+20)],'#86513c',.9)
    # Talus is accumulated below eroded walls, not on every vertical joint.
    for _ in range(max(3,w//150)):
        x=rng.uniform(35,w-35); height=rng.uniform(33,85); width=rng.uniform(48,104)
        top=bottom-height
        p=[(x-width,bottom),(x-width*.73,bottom-height*.22),
           (x-width*.35,bottom-height*.58),(x-9,top+5),(x+4,top),
           (x+width*.23,top+height*.40),(x+width*.65,bottom-height*.17),
           (x+width,bottom)]
        d.poly(p,rng.choice(('#b67b50','#bf8559','#a96947')),None)
        for _ in range(34):
            u=x+rng.uniform(-width*.72,width*.72)
            v=bottom-rng.uniform(3,height*.36)
            r=rng.uniform(1.3,4.9)
            d.poly([(u-r,v),(u-r*.15,v-r*.64),(u+r*.62,v-r*.25),
                    (u+r,v+r*.55),(u-r*.25,v+r*.75)],
                   rng.choice(('#8c553d','#d49a66','#a76845','#b9784d')),None)
    for _ in range(int(w*h/520)):
        x=rng.uniform(13,w-13);y=rng.uniform(13,bottom-3)
        length=rng.uniform(1.5,7)
        d.line([(x,y),(x+length,y+rng.uniform(-1,1))],
               rng.choice(('#d09b70','#9f664a','#b77b51','#c89165')),rng.uniform(.55,1.1))
    # Eroded cavities and resistant shelf lips read against the softer strata.
    # They are part of the face art; only FACE_SHELVES carries platform metadata.
    for x,y,rw,rh in {
        'stair_mesa': ((568,514,73,47),(691,349,59,42)),
        'rim_mesa': ((558,632,79,55),(825,485,63,46),(680,277,58,42)),
        'arch_mesa': ((277,257,51,38),),
    }.get(name,()):
        paint_rock_recess(d,x,y,rw,rh)
    for x0,x1,y in face_shelves(name):
        paint_face_shelf(d,x0,x1,y,bottom,rng)
    clipped(c,d,mask)
    c.line(profile,'#86533e',1.8)
    if name=='arch_mesa':
        # Follow the eroded inner edge. Do not fill the opening.
        aperture=shape[len(profile)+1:-1]
        c.line(aperture,'#86533e',1.5)
    # A thin light edge identifies the actual horizontal walking line.
    for x0,x1,y in ledges(name):
        c.line([(x0+2,y+1.6),(x1-2,y+1.6)],'#e6b985',1.25)


ART={f'frontier_terrain_{name}':flat_art(size,partial(paint,name=name),'stone')
     for name,(size,_) in PROFILES.items()}
ROLES={name:'terrain' for name in ART}
TARGETS=targets(ART)
