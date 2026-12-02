"""Interchangeable Automaton scenery cards.

The Works is a lavender-stone, brass-and-copper clockwork town; the Life
field is a different culture of square cells. Use the original painter for
its particular landmarks, not for the generic manufacturing districts.
Connected structures stay on a single plane. All continuous horizontal rails
and ground courses cross the seam; distinct objects stay inside the tile.
"""
from __future__ import annotations

import math

import numpy as np

from ._scenery_canvas import SceneryCanvas
from .artkit import mix
from .automaton import BLINKER, GLIDER, LIFE, WORKS, sierpinski

STONE = (132, 119, 153)
MORTAR = (93, 83, 117)
STONE_L = (171, 152, 178)
BRASS = (171, 128, 75)
BRASS_L = (217, 174, 114)
BRASS_D = (103, 77, 68)
IRON = (85, 84, 107)
IRON_L = (132, 128, 148)
IRON_D = (57, 54, 77)
COPPER = (155, 99, 82)
GLASS = (106, 133, 146)
LAMP = (237, 205, 133)
CELL_D = (32, 37, 72)
CELL_M = (51, 55, 98)
CELL_L = (78, 86, 139)
CELL_ON = (118, 207, 224)
CELL_AMBER = (206, 153, 91)


def _finish(art, c, tag, amount=.65):
    layer = c.layer()
    art.grain(layer, tag, amount)
    return layer


def _panel(c, x, y, w, h, body, dark, light):
    """Rectangular panel, with a narrow inset rim in the same plane."""
    c.rect(x, y, x+w, y+h, dark)
    c.rect(x+.002, y+.002, x+w-.002, y+h-.002, body)
    c.line([(x+.003,y+h-.003),(x+.003,y+.003),(x+w-.003,y+.003)],light,.0015)


def _pipe(c, points, width, color=BRASS, light=BRASS_L, shadow=BRASS_D):
    c.line(points, shadow, width+.004)
    c.line(points, color, width)
    # A narrow highlight follows the entire run, including the elbow.
    c.line([(x-.0015,y-.002) for x,y in points], light, width*.19)


def _wheel(c, x, y, r, *, color=BRASS, light=BRASS_L, dark=BRASS_D, teeth=16):
    """Open-spoked cog; only the spokes and rim have solid coverage."""
    for i in range(teeth):
        a = math.tau*i/teeth
        pts = []
        for rr, da in ((r*.84,-.38),(r,-.27),(r,.27),(r*.84,.38)):
            t = a + da*math.tau/teeth
            pts.append((x+rr*math.cos(t),y+rr*math.sin(t)))
        c.poly(pts, dark)
    pts = [(x+r*.87*math.cos(math.tau*i/80),y+r*.87*math.sin(math.tau*i/80)) for i in range(81)]
    c.line(pts,dark,r*.20)
    c.line(pts,color,r*.13)
    for i in range(7):
        a = math.tau*i/7+.12
        c.line([(x,y),(x+r*.84*math.cos(a),y+r*.84*math.sin(a))],dark,r*.105)
        c.line([(x,y),(x+r*.78*math.cos(a),y+r*.78*math.sin(a))],color,r*.065)
    c.line(pts[:25],light,r*.037)
    c.oval(x,y,r*.21,r*.21,dark)
    c.oval(x-.001,y-.001,r*.14,r*.14,light)
    c.oval(x,y,r*.06,r*.06,dark)


def _arch(c, x, top, width, bottom, color, *, rim=None):
    """A semicircular window or cut-out with upright jambs."""
    r = width/2
    centre_y = top+r
    points = [(x+r*math.cos(math.pi+i*math.pi/32),centre_y+r*math.sin(math.pi+i*math.pi/32)) for i in range(33)]
    c.poly(points+[(x+r,bottom),(x-r,bottom)],color)
    if rim is not None:
        c.line([(x-r,bottom)]+points+[(x+r,bottom)],rim,.003)


def _masonry(c, rng, x, y, w, h, body=STONE, dark=MORTAR, light=STONE_L, course=.023):
    c.rect(x,y,x+w,y+h,body)
    for row in range(int(h/course)+1):
        yy=y+row*course
        if yy+.002>=y+h:
            break
        c.line([(x,yy),(x+w,yy)],dark,.0012)
        c.line([(x,yy+.002),(x+w,yy+.002)],light,.0008)
        brick=course*2.5
        xx=x+brick*(.5 if row%2 else 1)
        while xx<x+w-.003:
            c.line([(xx,yy),(xx,min(y+h,yy+course))],dark,.001)
            if rng.random()<.22:
                c.line([(xx+.003,yy+.005),(min(x+w,xx+brick*.65),yy+.006)],mix(body,light,.45),.0012)
            xx+=brick


def automaton_works_sky(art):
    layer=art.opaque(art.ramp([(0.,WORKS['sky_top']),(.34,(161,157,211)),
                               (.62,(230,206,220)),(1.,(213,187,201))]))
    x=art.u[:1]
    # Broad periodic color bands, rather than a repeated landmark in the sky.
    for i,(height,amp,tone) in enumerate(((.36,.035,(242,226,239)),(.49,.021,(249,231,217)))):
        centre=height+amp*np.cos(math.tau*2*x+i)+.014*np.sin(math.tau*3*x)
        band=np.exp(-((art.v-centre)/(.035+i*.010))**2)
        art.light(layer,band*(.23+.10*np.cos(math.tau*x+i)),tone,.75)
    c=SceneryCanvas(art)
    rng=art.rand('clockwork sky clouds')
    for x,y,w in ((.16,.305,.16),(.49,.365,.18),(.79,.272,.21)):
        for i in range(9):
            t=(i-4)/4
            xx=x+t*w*.42
            yy=y+.021*t*t+rng.uniform(-.009,.009)
            rx=w*rng.uniform(.105,.17)
            ry=rng.uniform(.012,.025)*(1-.35*abs(t))
            c.oval(xx,yy+.006,rx,ry,(213,195,220))
            c.oval(xx,yy,rx,ry,(235,218,232))
    clouds=c.layer()
    art.put(layer,clouds[:,:,3],clouds[:,:,:3],.70)
    art.grain(layer,'works sky grain',.5)
    return layer


def _tower(c,rng,x,w,top,base,style,far=False):
    color=mix((124,116,157),(179,157,181),rng.uniform(.23,.90)) if far else mix(STONE,(179,151,160),rng.uniform(.12,.6))
    dark=mix(color,(68,62,97),.36)
    light=mix(color,(214,188,202),.40)
    c.rect(x,top+.022,x+w,base,color)
    c.rect(x,top+.022,x+w*.09,base,dark)
    c.rect(x+w*.89,top+.022,x+w,base,light)
    if style==0: # domed clockwork civic building
        c.oval(x+w/2,top+.023,w*.54,.031,color)
        c.rect(x+w*.14,top+.013,x+w*.86,top+.025,light)
        c.rect(x+w*.44,top-.019,x+w*.56,top+.002,dark)
        c.oval(x+w/2,top-.022,w*.11,.004,mix(BRASS,color,.4))
    elif style==1: # stepped chimney stacks and flues
        c.rect(x+w*.11,top+.008,x+w*.89,top+.032,dark)
        c.rect(x+w*.27,top-.022,x+w*.46,top+.009,color)
        c.rect(x+w*.23,top-.025,x+w*.50,top-.018,light)
        c.rect(x+w*.66,top-.012,x+w*.80,top+.01,color)
    elif style==2: # mansard shop roof
        c.poly([(x-.003,top+.03),(x+w*.17,top),(x+w*.83,top),(x+w+.003,top+.03)],dark)
        c.line([(x+w*.17,top),(x+w*.83,top)],light,.002)
    else: # tall clockwork tower
        c.rect(x+w*.12,top-.003,x+w*.88,top+.029,light)
        c.poly([(x+w*.10,top),(x+w*.5,top-.038),(x+w*.9,top)],dark)
        c.oval(x+w*.5,top+.041,w*.24,w*.24,dark)
        c.oval(x+w*.5,top+.041,w*.18,w*.18,mix(BRASS_L,color,.4))
        c.line([(x+w*.5,top+.041-w*.12),(x+w*.5,top+.041),(x+w*.58,top+.043)],dark,.0016)
    # Cornices and restrained inset punched openings.
    yy=top+.055
    n=max(1,int(w/.018))
    while yy<base-.012:
        c.line([(x+.002,yy-.005),(x+w-.002,yy-.005)],dark,.001)
        for i in range(n):
            xx=x+w*(i+.5)/n
            ww=min(.009,w*.55/n)
            _arch(c,xx,yy,ww,yy+.014,dark)
            if rng.random()<.62:
                _arch(c,xx,yy+.002,ww*.62,yy+.012,mix(LAMP,color,.62 if far else .45))
        yy+=.037


def automaton_clockwork_skyline(art):
    c=SceneryCanvas(art)
    rng=art.rand('works city fabric')
    c.rect(-.02,.665,1.02,1.01,(132,119,153))
    for i in range(23):
        x=.024+.041*i+rng.uniform(-.004,.002)
        w=rng.uniform(.027,.040)
        top=.47+.068*math.cos(math.tau*(x*2.2+.1))+rng.uniform(-.035,.035)
        if x+w<.984:
            _tower(c,rng,x,w,top,.68,i%4,far=True)
    # Uneven blocks, not a sequence of repeated oversized clock towers.
    for x,w,top,style in ((.032,.072,.43,2),(.108,.047,.355,3),(.167,.101,.477,0),
                          (.292,.078,.46,1),(.376,.064,.384,2),(.45,.116,.514,2),
                          (.588,.053,.33,3),(.646,.093,.402,0),(.76,.083,.493,1),(.864,.102,.436,2)):
        _tower(c,rng,x,w,top,.71,style)
    c.rail(.704,.024,(128,112,145),(167,150,176),(111,98,136))
    layer=_finish(art,c,'city grain')
    art.tint(layer,art.band(.60,.23)*layer[:,:,3],(201,176,198),.20)
    return layer


def automaton_aqueduct(art):
    c=SceneryCanvas(art)
    rng=art.rand('aqueduct masonry')
    # Rail and aqueduct stay on the same depth plane. No train baked in.
    c.rect(-.02,.725,1.02,1.01,(121,116,139))
    _masonry(c,rng,-.02,.468,1.04,.265,STONE,MORTAR,STONE_L,.021)
    for i in range(8):
        x=(i+.5)/8
        _arch(c,x,.529,.092,.733,(0,0,0,0))
        # An arch ring made of individual radial voussoirs.
        r=.046; cy=.575
        for k in range(11):
            a=math.pi+math.pi*k/11+.013
            b=math.pi+math.pi*(k+1)/11-.013
            c.poly([(x+rr*math.cos(t),cy+rr*math.sin(t)) for rr,t in
                    ((r,a),(r+.015,a),(r+.015,b),(r,b))],
                   mix(STONE_L,STONE,rng.uniform(.1,.6)))
        c.line([(x-r-.004,.58),(x-r-.004,.733)],STONE_L,.0025)
        c.line([(x+r+.004,.58),(x+r+.004,.733)],MORTAR,.003)
    c.rail(.456,.018,STONE_L,(193,173,196),MORTAR)
    c.rail(.441,.016,BRASS_D,BRASS_L,IRON_D)
    c.rail(.429,.007,IRON,IRON_L,IRON_D)
    c.rail(.398,.005,IRON,IRON_L,IRON_D)
    for i in range(20):
        x=(i+.5)/20
        c.rect(x-.002,.396,x+.002,.439,IRON)
        c.oval(x,.396,.004,.003,BRASS_L)
    # The first and last piers have identical edge courses.
    for y in (.477,.494,.716,.725):
        c.line([(-.02,y),(1.02,y)],MORTAR,.002)
    # Bottom footing is continuous, holes end exactly at the sill.
    c.rail(.733,.022,(126,110,146),STONE_L,MORTAR)
    for yy in (.78,.83,.88,.93,.98):
        c.line([(-.02,yy),(1.02,yy)],(104,98,126),.001)
    return _finish(art,c,'aqueduct grain')


def _shop(c,rng,x,w,top,base,style):
    stone=mix((125,112,148),(179,154,160),rng.uniform(.15,.82))
    dark=mix(stone,IRON_D,.45)
    light=mix(stone,STONE_L,.48)
    _masonry(c,rng,x,top+.047,w,base-top-.047,stone,dark,light,.027)
    if style==0: # broad sawtooth workshop
        c.poly([(x-.005,top+.049),(x+w*.30,top),(x+w*.30,top+.028),
                (x+w*.68,top-.005),(x+w*.68,top+.022),(x+w+.005,top+.049)],IRON)
        c.line([(x-.005,top+.049),(x+w*.30,top),(x+w*.30,top+.028),(x+w*.68,top-.005)],IRON_L,.003)
    elif style==1: # clockmaker's shop with rounded roof
        cx=x+w*.5
        arch=[(cx+w*.54*math.cos(math.pi+i*math.pi/40),
               top+.047+.045*math.sin(math.pi+i*math.pi/40)) for i in range(41)]
        c.poly(arch,BRASS_D)
        crown=[(cx+w*.49*math.cos(math.pi+i*math.pi/40),
                top+.047+.039*math.sin(math.pi+i*math.pi/40)) for i in range(41)]
        c.poly(crown,COPPER)
        for j in range(1,7):
            xx=(j-3.5)/4
            a=cx+xx*w*.49
            yy=top+.047-.039*math.sqrt(1-xx*xx)
            c.line([(a,yy),(a,top+.047)],BRASS_D,.0016)
        c.line(crown[:21],BRASS_L,.002)
        c.rect(x-.004,top+.047,x+w+.004,top+.06,IRON)
    else: # pitched workshop and chimney stack
        c.poly([(x-.006,top+.053),(x+w*.48,top),(x+w+.006,top+.053)],IRON)
        c.line([(x-.006,top+.053),(x+w*.48,top),(x+w+.006,top+.053)],IRON_L,.003)
        c.rect(x+w*.76,top-.035,x+w*.90,top+.032,dark)
        c.rect(x+w*.73,top-.039,x+w*.93,top-.031,light)
    c.rect(x-.003,top+.05,x+w+.003,top+.06,dark)
    for i in range(max(2,int(w/.037))):
        xx=x+w*(i+.5)/max(2,int(w/.037))
        _arch(c,xx,top+.079,.022,top+.127,IRON_D,rim=light)
        _arch(c,xx,top+.083,.015,top+.122,mix(GLASS,LAMP,rng.uniform(.1,.7)))
        c.line([(xx,top+.084),(xx,top+.122)],dark,.0016)
        c.line([(xx-.008,top+.102),(xx+.008,top+.102)],dark,.0015)
    # Enclosed doors, ventilators and surface ducts attached to the building.
    _arch(c,x+w*.48,base-.078,w*.35,base,IRON_D,rim=light)
    if style==1:
        _wheel(c,x+w*.50,top+.023,.024,teeth=12)
    else:
        _pipe(c,[(x+w*.09,base-.005),(x+w*.09,top+.16),
                 (x+w*.25,top+.143),(x+w*.87,top+.143)],.008)
        for xx in (x+w*.13,x+w*.75):
            c.rect(xx-.002,top+.137,xx+.004,top+.15,BRASS_D)


def automaton_workshop_rows(art):
    c=SceneryCanvas(art)
    rng=art.rand('workshop street')
    c.rect(-.02,.73,1.02,1.02,(110,104,128))
    c.rail(.716,.020,(142,127,146),STONE_L,IRON_D)
    for x,w,top,style in ((.025,.157,.449,0),(.204,.108,.518,2),(.339,.137,.398,1),
                          (.503,.172,.495,0),(.704,.108,.433,2),(.846,.126,.51,1)):
        _shop(c,rng,x,w,top,.716,style)
    # Street infrastructure and occasional low green planters; no characters.
    for x in (.193,.324,.49,.69,.831):
        c.line([(x,.716),(x,.598),(x+.008,.588)],IRON_D,.004)
        c.oval(x+.009,.591,.007,.009,BRASS_D)
        c.oval(x+.009,.591,.004,.006,LAMP)
    c.rail(.739,.011,(101,99,122),(147,138,155),(83,78,102))
    return _finish(art,c,'shop grain')


def automaton_factory_hall(art):
    c=SceneryCanvas(art)
    rng=art.rand('factory wall')
    # Interior shell occupies the opaque back card, not the foreground.
    c.rect(-.02,-.02,1.02,1.02,(104,96,124))
    _masonry(c,rng,-.02,.15,1.04,.67,(117,105,134),(99,89,118),(134,120,150),.032)
    for i in range(7):
        x=(i+.5)/7
        _arch(c,x,.298,.098,.608,(67,64,93),rim=(150,130,158))
        _arch(c,x,.312,.075,.578,(157,149,158),rim=(80,77,105))
        for j in (-1,0,1):
            xx=x+j*.019
            c.line([(xx,.341),(xx,.578)],(96,87,118),.0035)
        for y in (.386,.438,.49,.542):
            c.line([(x-.036,y),(x+.036,y)],(96,87,118),.003)
        c.rect(x-.052,.583,x+.052,.592,(160,145,162))
        c.rect(x-.052,.592,x+.052,.602,(78,72,102))
    for y,h in ((.173,.035),(.252,.017),(.644,.018),(.802,.022)):
        c.rail(y,h,(97,89,119),(147,133,157),(73,67,97))
    c.rect(-.02,.824,1.02,1.01,(81,79,107))
    layer=_finish(art,c,'factory shell',.85)
    art.tint(layer,art.band(.43,.24),(200,162,142),.12)
    return layer


def _machine_base(c,x,w,base,h):
    _panel(c,x,base-h,w,h,IRON,IRON_D,IRON_L)
    for i in (.12,.88):
        c.oval(x+w*i,base-h+.012,.003,.003,BRASS)
        c.rect(x+w*i-.008,base-.001,x+w*i+.008,base+.008,IRON_D)


def _motor(c,x,y,w,h):
    _panel(c,x,y,w,h,BRASS_D,IRON_D,BRASS_L)
    c.rect(x+w*.14,y+.005,x+w*.84,y+h-.005,IRON)
    for i in range(7):
        xx=x+w*(.18+.10*i)
        c.line([(xx,y+.008),(xx,y+h-.008)],IRON_D,.003)
        c.line([(xx+.003,y+.008),(xx+.003,y+h-.008)],IRON_L,.001)
    c.oval(x+w*.84,y+h*.5,h*.34,h*.34,BRASS_D)
    c.oval(x+w*.84,y+h*.5,h*.17,h*.17,BRASS_L)


def automaton_machine_bays(art):
    c=SceneryCanvas(art)
    # Floor and the foundations of these machine tools are one layer.
    c.rect(-.02,.742,1.02,1.01,(94,89,114))
    c.rail(.742,.015,(106,100,126),IRON_L,IRON_D)
    # Free-standing shaft support frames are deliberately in this card,
    # including their feet; the same tools can appear outdoors or inside.
    for x in (.024,.294,.723,.979):
        _panel(c,x-.006,.321,.012,.416,IRON,IRON_D,IRON_L)
        c.poly([(x-.015,.342),(x+.015,.342),(x+.006,.379),(x-.006,.379)],BRASS_D)
        c.rect(x-.013,.73,x+.013,.746,IRON_D)
    # Overhead line shaft drives separate work bays, crossing the seam.
    _pipe(c,[(-.02,.343),(1.02,.343)],.013,IRON,IRON_L,IRON_D)
    for x in (.08,.246,.449,.653,.851,.94):
        c.rect(x-.009,.329,x+.009,.358,BRASS_D)
        c.rect(x-.009,.331,x+.009,.335,BRASS_L)
    # Lathe: aligned bed, headstock, chuck, carriage and tailstock.
    x=.035; w=.245; base=.738
    _machine_base(c,x,w,base,.048)
    c.rect(x+.018,.605,x+w-.018,.635,IRON_D)
    c.rect(x+.018,.605,x+w-.018,.612,IRON_L)
    for xx in (x+.025,x+w-.04):
        c.rect(xx,.633,xx+.026,.692,IRON)
    _panel(c,x+.018,.55,.056,.057,BRASS,BRASS_D,BRASS_L)
    _wheel(c,x+.039,.544,.027,teeth=16)
    _pipe(c,[(x+.039,.519),(x+.039,.355)],.006,BRASS,BRASS_L,BRASS_D)
    c.rect(x+.074,.567,x+.21,.577,IRON_L)
    c.rect(x+.074,.559,x+.087,.585,BRASS_D)
    c.rect(x+.13,.59,x+.163,.61,COPPER)
    c.rect(x+.145,.574,x+.152,.59,IRON_L)
    _panel(c,x+.206,.552,.022,.053,IRON,IRON_D,IRON_L)
    _wheel(c,x+.227,.578,.013,teeth=12)
    # Mechanical press with vertical guide rails and a crank.
    x=.326; w=.17
    _machine_base(c,x,w,.738,.045)
    for xx in (x+.014,x+w-.033):
        _panel(c,xx,.438,.019,.253,IRON,IRON_D,IRON_L)
    _panel(c,x+.007,.421,w-.014,.052,BRASS_D,IRON_D,BRASS_L)
    _wheel(c,x+.085,.438,.038,teeth=20)
    _pipe(c,[(x+.085,.401),(x+.085,.354)],.008)
    c.rect(x+.077,.477,x+.093,.596,IRON_L)
    c.rect(x+.046,.59,x+.124,.614,BRASS_D)
    _panel(c,x+.023,.647,w-.046,.028,IRON,IRON_D,IRON_L)
    # Bench for parallel cylindrical stock and a motor cabinet.
    x=.546; w=.155
    _machine_base(c,x,w,.738,.054)
    _motor(c,x+.013,.596,w-.026,.073)
    for xx in (x+.026,x+w-.049):
        c.rect(xx,.664,xx+.021,.69,IRON_D)
        c.rect(xx+.003,.664,xx+.007,.688,IRON_L)
    c.rect(x+.014,.679,x+w-.014,.69,IRON_D)
    _wheel(c,x+w-.026,.597,.022,teeth=14)
    c.rect(x+.025,.57,x+.135,.583,IRON_D)
    for i in range(4):
        c.rect(x+.032+i*.026,.552,x+.043+i*.026,.571,BRASS)
    _pipe(c,[(x+w-.026,.573),(x+w-.026,.356)],.007)
    # Smaller gear cutting cabinet and linked ventilation trunk.
    x=.764; w=.204
    _machine_base(c,x,w,.738,.049)
    _panel(c,x+.015,.485,w-.03,.201,(107,99,124),IRON_D,IRON_L)
    _panel(c,x+.029,.506,.11,.103,IRON_D,BRASS_D,BRASS_L)
    _wheel(c,x+.064,.551,.034,teeth=18)
    _wheel(c,x+.112,.579,.021,teeth=12,color=COPPER)
    for y in (.511,.535,.559):
        c.oval(x+.161,y,.005,.005,LAMP)
    for i in range(5):
        c.rect(x+.032,.625+i*.009,x+w-.032,.629+i*.009,IRON_D)
    _pipe(c,[(x+.067,.485),(x+.067,.384),(x+.119,.367),(x+.119,.352)],.017)
    return _finish(art,c,'machine grain')


def automaton_service_gantry(art):
    c=SceneryCanvas(art)
    # Sparse overhead member, deliberately away from the play band.
    c.rail(.252,.019,IRON_D,IRON_L,(46,43,65))
    c.rail(.316,.013,IRON,IRON_L,IRON_D)
    for i in range(12):
        x=i/12
        c.line([(x,.271),(x+1/24,.316),(x+1/12,.271)],IRON,.004)
        c.oval(x+1/24,.318,.003,.003,BRASS_D)
    for x in (.13,.48,.83):
        c.rect(x-.006,.327,x+.006,.348,IRON_D)
        c.oval(x,.354,.015,.008,BRASS_D)
        c.oval(x,.356,.009,.004,(212,165,100))
    return _finish(art,c,'gantry grain')


def automaton_life_sky(art):
    layer=art.opaque(art.ramp([(0.,LIFE['top']),(.36,(25,30,68)),(.58,(64,55,115)),(1.,(33,32,69))]))
    x=art.u[:1]
    # A low-frequency periodic nebula; avoid repeating a central galaxy disc.
    for i,(y,w,col) in enumerate(((.42,.095,(111,104,182)),(.54,.065,(87,120,175)))):
        centre=y+.034*np.cos(math.tau*x*(i+1)+i)
        light=np.exp(-((art.v-centre)/w)**2)*(.15+.09*np.cos(math.tau*x*2+i))
        art.light(layer,light,col,.95)
    rng=art.rand('cell cosmos')
    c=SceneryCanvas(art)
    for _ in range(340):
        xx,yy=rng.uniform(.012,.988),rng.uniform(.055,.57)
        r=rng.uniform(.0006,.0015)
        col=mix((48,53,104),(163,188,229),rng.uniform(.25,.82))
        c.rect(xx-r,yy-r,xx+r,yy+r,col)
    stars=c.layer()
    art.put(layer,stars[:,:,3],stars[:,:,:3])
    art.grain(layer,'cell sky grain',.5)
    return layer


def life_generations(pattern, steps):
    """Conway B3/S23 on an unbounded lattice; use for displayed generations."""
    from collections import Counter
    live={(x,y) for y,row in enumerate(pattern) for x,value in enumerate(row) if value=='1'}
    yield frozenset(live)
    for _ in range(steps):
        counts=Counter((x+dx,y+dy) for x,y in live for dx in (-1,0,1) for dy in (-1,0,1) if (dx,dy)!=(0,0))
        live={p for p,n in counts.items() if n==3 or (n==2 and p in live)}
        yield frozenset(live)


def _pattern(c, cells, x, y, unit, color=CELL_ON):
    for xx,yy in sorted(cells):
        c.rect(x+(xx+.13)*unit,y+(yy+.13)*unit,x+(xx+.87)*unit,y+(yy+.87)*unit,color)


def _cell_block(c,x,y,nx,ny,unit,*,lit=(),color=CELL_M):
    """Orthographic cell courses. Lighting does not change silhouette alpha."""
    c.rect(x,y,x+nx*unit,y+ny*unit,CELL_D)
    live=set(lit)
    for j in range(ny):
        for i in range(nx):
            a=x+i*unit; b=y+j*unit
            tone=mix(color,CELL_L,.09*((i+2*j)%4))
            if (i,j) in live:
                tone=mix(color,CELL_ON,.69)
            c.rect(a+unit*.065,b+unit*.065,a+unit*.935,b+unit*.935,tone)
            c.line([(a+unit*.08,b+unit*.92),(a+unit*.08,b+unit*.08),(a+unit*.92,b+unit*.08)],mix(tone,CELL_L,.46),max(.00065,unit*.048))


def automaton_cell_terraces(art):
    c=SceneryCanvas(art)
    rng=art.rand('life terrace arrangement')
    c.rect(-.02,.681,1.02,1.01,(43,45,81))
    # The horizontal grid course at the seam has no vanishing point.
    for j in range(11):
        y=.683+j*.029
        c.line([(-.02,y),(1.02,y)],(55,58,100),.0014)
        for i in range(1,40):
            xx=i/40
            c.line([(xx,y),(xx,min(y+.029,1.02))],(53,56,96),.001)
    for i in range(28):
        x=.026+i*.034
        h=rng.randint(2,7)
        w=rng.randint(2,4)
        unit=.008
        if x+w*unit<.984:
            _cell_block(c,x,.661-h*unit,w,h+3,unit,color=(63,64,110))
    # Low clusters of raised stepped cell landforms, with genuine open gaps.
    for x,w,h in ((.037,8,8),(.171,11,5),(.321,8,12),(.476,13,7),(.689,9,11),(.856,10,6)):
        s=.012
        _cell_block(c,x,.678-h*s,w,h+4,s,color=(65,69,118))
        if w>=8:
            _cell_block(c,x+2*s,.678-(h+3)*s,w-4,3,s,color=(75,78,127))
        for i in range(w):
            if rng.random()<.28:
                _pattern(c,{(0,0)},x+i*s,.678-h*s,s,(98,159,196))
    c.rail(.731,.008,(57,62,102),(76,82,128),(37,40,73))
    return _finish(art,c,'terrace grain',.38)


def automaton_cell_lattice(art):
    """Open cellular country with low stepped substrates and etched buses.

    All circuits are orthographic and laid on actual cell surfaces. The
    recurring courses are horizontal; local relay junctions do not touch
    the tile boundaries, so either direct or mirrored wrapping works.
    """
    c=SceneryCanvas(art)
    rng=art.rand('open lattice')
    c.rect(-.02,.625,1.02,1.02,(37,43,81))
    # Long flat grid courses behind low raised terraces.
    for i in range(15):
        y=.625+i*.025
        c.line([(-.02,y),(1.02,y)],(56,66,113),.0015)
        for j in range(1,40):
            xx=j/40
            c.line([(xx,y),(xx,y+.025)],(48,57,98),.001)
    for x,n,h in ((.022,8,3),(.19,10,5),(.426,6,2),(.57,13,4),(.846,7,3)):
        s=.018
        y=.625-h*s
        _cell_block(c,x,y,n,h+1,s,color=(63,72,119))
        if h>=4:
            _cell_block(c,x+2*s,y-s,n-4,1,s,color=(77,88,138))
        for j in range(1,n-1):
            if rng.random()<.40:
                _pattern(c,{(0,0)},x+j*s,y,s,(107,176,201))
    # Two continuous carrier buses and irregular, right-angled branches.
    for yy,tone in ((.649,(71,126,166)),(.696,(149,117,143)),(.767,(72,127,160))):
        c.line([(-.02,yy),(1.02,yy)],(29,36,70),.009)
        c.line([(-.02,yy),(1.02,yy)],tone,.0025)
    for x,y0,span,y1 in ((.058,.649,.072,.695),(.247,.696,.088,.764),(.43,.649,.061,.696),(.62,.696,.086,.763),(.84,.649,.072,.696)):
        xx=x+span
        c.line([(x,y0),(x,y1),(xx,y1)],(29,36,70),.009)
        c.line([(x,y0),(x,y1),(xx,y1)],(104,169,190),.0025)
        c.rect(x-.005,y0-.005,x+.005,y0+.005,(84,143,183))
        c.rect(xx-.006,y1-.006,xx+.006,y1+.006,(189,156,110))
    return _finish(art,c,'lattice grain',.38)


def automaton_cell_towers(art):
    c=SceneryCanvas(art)
    s=.016
    c.rect(-.02,.759,1.02,1.01,(33,36,69))
    c.rail(.758,.009,CELL_M,CELL_L,CELL_D)
    shapes=((.03,7,13),(.164,9,8),(.34,6,19),(.475,11,11),(.697,8,16),(.863,7,7))
    generations=list(life_generations(GLIDER,4))
    still_life=frozenset({(0,0),(1,0),(0,1),(1,1)})
    for i,(x,nx,ny) in enumerate(shapes):
        y=.758-ny*s
        _cell_block(c,x,y,nx,ny,s,color=mix(CELL_M,(63,69,119),i%3*.26))
        if i in (0,2,4):
            _cell_block(c,x+s,y-3*s,nx-2,3,s,color=CELL_L)
        # Live panels have a dark inset perimeter and actual Life states.
        panel_w=(nx-2)*s
        panel_h=5*s
        py=y+2*s
        _panel(c,x+s,py,panel_w,panel_h,(27,31,58),CELL_L,(108,119,165))
        state=(still_life if i==1 else
               next(life_generations(BLINKER,0)) if i==3 else
               generations[i%len(generations)])
        lowx=min(a for a,b in state); lowy=min(b for a,b in state)
        centered={(a-lowx,b-lowy) for a,b in state}
        _pattern(c,centered,x+s+(panel_w-3*s*.8)*.5,py+s,s*.8)
        if ny>=11:
            for j in range(2,nx-1,2):
                _pattern(c,{(0,0)},x+j*s,y+(ny-3)*s,s,CELL_AMBER)
    return _finish(art,c,'cell tower grain',.35)


def automaton_cell_relays(art):
    c=SceneryCanvas(art)
    c.rect(-.02,.76,1.02,1.01,CELL_D)
    c.rail(.745,.015,CELL_M,CELL_L,CELL_D)
    # Routed square-grid conductors continue across the panel edges.
    for yy,tone in ((.706,(65,123,156)),(.729,(124,105,132))):
        c.line([(-.02,yy),(1.02,yy)],tone,.003)
        c.line([(-.02,yy+.005),(1.02,yy+.005)],CELL_M,.006)
    # Different relay profiles with space between, no floating displays.
    for i,(x,w,top) in enumerate(((.032,.16,.49),(.264,.113,.593),(.455,.23,.433),(.789,.176,.535))):
        n=max(4,int(w/.015)); s=w/n
        h=math.ceil((.745-top)/s)
        y=.745-h*s
        for xx in (x+s,x+w-2*s):
            _cell_block(c,xx,y,1,h,s,color=CELL_M)
            c.line([(xx+s/2,.706),(xx+s/2,y+s)],(72,125,162),.002)
        ph=s*min(8,h-2)
        _cell_block(c,x,y,n,round(ph/s),s,color=CELL_L)
        _panel(c,x+s*.65,y+s*.65,w-1.3*s,ph-1.3*s,(25,32,58),CELL_D,(100,113,155))
        if i==2:
            rows=sierpinski(8)
            unit=min((w-2*s)/len(rows[0]),(ph-2*s)/len(rows))
            state={(a,b) for b,row in enumerate(rows) for a,v in enumerate(row) if v=='1'}
            _pattern(c,state,x+(w-len(rows[0])*unit)/2,y+s,unit,CELL_AMBER)
        else:
            pattern=BLINKER if i==1 else GLIDER
            states=list(life_generations(pattern,3))
            unit=min((w-2*s)/15,(ph-2*s)/5)
            for j,state in enumerate(states[:3]):
                a0=min(a for a,b in state); b0=min(b for a,b in state)
                _pattern(c,{(a-a0,b-b0) for a,b in state},x+s+j*4.3*unit,y+1.4*s,unit)
        c.rail(.77,.007,CELL_M,CELL_L,CELL_D)
    return _finish(art,c,'relay grain',.35)


def automaton_cell_edge(art):
    c=SceneryCanvas(art)
    # Foreground blocks stay low even at camera extremes. Large clear gaps
    # keep the layer a framing element rather than false gameplay terrain.
    s=.021
    for x,nx,ny in ((.08,3,3),(.24,5,1),(.56,4,2),(.85,4,4)):
        y=.680-ny*s
        _cell_block(c,x,y,nx,ny+7,s,color=(32,38,68))
        for i in range(nx):
            if (i+nx)%3==0:
                _pattern(c,{(0,0)},x+i*s,y,s,(76,131,164))
    return _finish(art,c,'foreground cells',.35)
