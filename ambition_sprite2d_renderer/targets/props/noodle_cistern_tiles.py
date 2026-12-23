"""Flat modular cistern masonry and coping, intentionally edge-filled tiles.

Unlike independent scenery silhouettes, these cover grid cells exactly. The
scene composer can repeat the logical frame in either axis. No water physics.
"""
from PIL import Image
from functools import lru_cache, partial
from random import Random
from math import hypot
from ...authoring.common_draw import Canvas
from ._incidental_prop_art import PropArt, targets
from ._noodle_flat_art import rect, arc, clip
from .noodle_temple_sanctuary import tile, TEAL, DOUGH, GILT

MORTAR='#354b45'


def masonry(c):
    w,h=c.size
    rect(c,0,0,w,h,MORTAR)
    # Pressed ravioli blocks, alternate courses within a seamless 32x32 tile.
    for y in (8,24):
        centers=(8,24) if y==8 else (0,16,32)
        for x in centers:
            tile(c,x,y,15,14,('#394e46','#60786c','#7f9985','#a6b69a'))
    # A restrained edge highlight, no simulated extrusion.
    c.line([(0,1),(w,1)],'#637d70',.6)


def cloister(c):
    """Lay staggered courses of limestone behind the chapel arches."""
    w,h=c.size
    rect(c,0,0,w,h,'#394254')
    rng=Random(154)
    for row in range(6):
        y=row*48
        for x in range(-64*(row%2),w,128):
            shade=rng.choice(('#495367','#50596c','#4a5469','#465064'))
            rect(c,x+1,y+1,x+127,y+47,shade)
            c.line([(x+2,y+2),(x+125,y+2)],'#606779',1.5)
            c.line([(x+2,y+45),(x+125,y+45)],'#41495e',2)
            for _ in range(5):
                a=x+rng.uniform(6,95)
                b=y+rng.uniform(5,42)
                c.line([(a,b),(a+rng.uniform(3,26),b-.6)],'#545e71',1)
            if (row+x//64)%5==0 and 0<=x<w-64:
                # A small rotella stamp on selected blocks.
                cx,cy=x+64,y+24
                c.disk((cx,cy),16,'#465064','#596478',2)
                for dx,dy in ((0,10),(8,5),(8,-5),(0,-10),(-8,-5),(-8,5)):
                    c.disk((cx+dx,cy+dy),3.5,'#566175',None)
                c.disk((cx,cy),4,'#596478',None)


def shade_band(c, stops):
    """Interpolate the shadow between each pair of horizontal courses."""
    for (a, start), (b, end) in zip(stops, stops[1:]):
        for y in range(a,b):
            alpha = round(start + (end-start)*(y-a)/(b-a))
            rect(c,0,y,c.size[0],y+1,(16,21,37,alpha))


def sill(c):
    """One arch bay with a stepped pier base and recessed slate panels."""
    w,h = c.size
    shade_band(c, [(0,0),(36,36),(64,120)])
    rect(c,0,64,w,h,'#354150')
    for y,height,color in ((64,5,'#89806b'),(69,10,'#635e56'),(79,5,'#464552'),
                           (84,4,'#756d60'),(88,10,'#272f41'),(98,4,'#414957')):
        rect(c,0,y,w,y+height,color)
    for left,right in ((-40,256),(280,516),(764,1000),(1024,w+40)):
        def panel(inset, color):
            l,r = left+inset,right-inset
            t,b = 112+inset,259-inset
            cut = 16
            c.poly([(l,t+cut),(l+cut,t),(r-cut,t),(r,t+cut),
                    (r,b-cut),(r-cut,b),(l+cut,b),(l,b-cut)],color,None)
        panel(0,'#48515b')
        panel(4,'#242d3c')
        # Light from the chapel reaches the lower bevel behind the sill.
        for y in range(123,248):
            margin=11+max(0,139-y,y-231)
            light=round(17*(1-((y-218)/95)**2))
            rect(c,left+margin,y,right-margin,y+1,(40+light,49+light,64+light,255))
        c.line([(left+28,246),(right-28,246)],'#424957',3)
    rect(c,0,266,w,h,'#283343')
    rect(c,0,266,w,274,'#444c54')
    def block(half,y,y2,color):
        rect(c,640-half,y,640+half,y2,color)
    for side in (-1,1):
        x = 640+side*96
        c.poly([(x,63),(x-side*24,47),(x-side*24,32),
                (640,32),(640,64)],'#565661',None)
        c.line([(x-side*28,36),(x-side*28,49),(x-side*16,62)],'#767270',4)
    for half,y,y2,color in ((74,26,32,'#8b806b'),(74,32,39,'#675f57'),
                             (100,58,68,'#887c67'),(100,68,78,'#504d4e'),
                             (92,78,208,'#494c55'),(82,86,198,'#343746'),
                             (76,94,192,'#51535a'),(99,208,216,'#726a60'),
                             (105,216,238,'#424653'),(113,238,247,'#6d665e'),
                             (113,247,269,'#3d4350')):
        block(half,y,y2,color)
    c.disk((640,143),33,'#3e4350','#676468',4)
    for dx,dy in ((0,20),(17,10),(17,-10),(0,-20),(-17,-10),(-17,10)):
        c.disk((640+dx,143+dy),7,'#606069',None)
    c.disk((640,143),7,'#766f65',None)


def gallery_shadow(c):
    """Cast a soft shadow below the lower lip of the gallery."""
    shade_band(c, [(0,0),(26,80),(48,207),(63,194),(88,101),(124,34),(168,0)])


def paving(c):
    """A plan view of pressed stone slabs with no projected sides."""
    w,h=c.size
    rect(c,0,0,w,h,'#354b45')
    rect(c,1,1,w-1,h-1,'#657b6b','#4a6257',.7)
    rect(c,2.5,2.5,w-2.5,h-2.5,'#758979')
    c.line([(4,4),(w-4,4)],'#819483',.7)
    for x,y in ((8,12),(21,24),(25,8),(13,19)):
        c.disk((x,y),.65,'#647969',None)


def coping(c):
    w,h=c.size
    rect(c,0,0,w,h,'#665741')
    rect(c,0,0,w,3,'#c4ad74')
    rect(c,0,3,w,11,'#a08d5b')
    rect(c,0,11,w,h,'#685e42')
    for x in (8,24):
        c.disk((x,7),3.6,'#6a644b','#d3b984',.8)
        for i in range(6):
            import math
            a=math.tau*i/6
            c.line([(x,7),(x+2.6*math.cos(a),7+2.6*math.sin(a))],'#c1ad77',.65)
    c.line([(0,1),(w,1)],'#e4d4a0',.8)


def entrance_pier(c):
    """Square entrance pier elevation; all four faces share this profile."""
    w,h=c.size
    stone=('#354b47','#526b61','#708778','#99a992')
    brass=('#665641','#9e8554','#c4ab70','#e4d09c')
    rect(c,0,0,w,h,stone[0])
    rect(c,5,0,w-5,h,stone[1])
    # A continuous square pier with recessed fluted pasta panels.
    for top,bottom in ((100,326),(334,560),(568,764)):
        rect(c,12,top,w-12,bottom,stone[0],stone[2],1.5)
        rect(c,19,top+7,w-19,bottom-7,stone[1])
        for x in (27,45,63,81,99,117):
            rect(c,x-4,top+14,x+4,bottom-14,stone[0])
            c.line([(x+3,top+15),(x+3,bottom-15)],stone[2],1.6)
        for y in (top+8,bottom-8):
            c.line([(22,y),(w-22,y)],stone[2],1.5)
    # The cap, base and segment seams remain rectangular in elevation.
    for y,hh in ((0,15),(16,12),(28,26),(56,12),(78,16),
                 (326,8),(560,8),(770,12),(797,12),(822,22),(846,18)):
        rect(c,0,y,w,y+hh,brass[1] if hh<=16 else stone[2])
        c.line([(0,y+1),(w,y+1)],brass[2] if hh<=16 else stone[3],1.4)
        c.line([(0,y+hh-1),(w,y+hh-1)],stone[0],1.2)
    for y in (65,789):
        tile(c,w/2,y,48,24,brass)
    # Frontal pressed ravioli stones on the capital and pedestal.
    for y in (39,813):
        for x in (23,72,121):
            tile(c,x,y,40,19,stone)


def entrance_lintel(c):
    """Repeatable frontal entablature, with straight edge moldings."""
    w,h=c.size
    stone=('#354b47','#526b61','#708778','#99a992')
    brass=('#665641','#9e8554','#c4ab70','#e4d09c')
    rect(c,0,0,w,h,stone[0])
    rect(c,0,10,w,h-12,stone[1])
    for y,hh in ((0,8),(10,5),(72,9),(84,12)):
        rect(c,0,y,w,y+hh,brass[1]);c.line([(0,y+1),(w,y+1)],brass[2],1.4)
        c.line([(0,y+hh-1),(w,y+hh-1)],stone[0],1)
    for x in (32,96):
        tile(c,x,44,53,47,stone)
        tile(c,x,44,27,25,brass)
        c.line([(x-8,44),(x+8,44)],brass[0],1.6)
        c.line([(x,36),(x,52)],brass[0],1.6)


def _fractured_pier(c, *, hanging):
    """A broken elevation, with no receding faces."""
    w,h=c.size
    full=Canvas((144,864),super_scale=c.s)
    entrance_pier(full)
    layer=Canvas(c.size,super_scale=c.s)
    top=0 if hanging else 864-h
    layer.image.alpha_composite(full.image.crop((0,top*c.s,w*c.s,(top+h)*c.s)))
    if hanging:
        edge=[(144,0),(144,h-92),(129,h-83),(120,h-50),(97,h-57),
              (80,h-16),(63,h-5),(46,h-37),(26,h-28),(19,h-70),(0,h-82),(0,0)]
        fractures=[[(144,h-92),(110,h-115),(92,h-156),(96,h-188)],
                   [(46,h-37),(59,h-80),(47,h-115),(68,h-137)]]
    else:
        edge=[(0,h),(0,62),(17,55),(23,22),(41,29),(56,5),(79,17),
              (94,52),(112,46),(126,91),(144,97),(144,h)]
        fractures=[[(56,5),(64,60),(48,99),(58,134)],
                   [(144,97),(111,119),(103,149),(75,159)]]
    for points in fractures:
        layer.line([(x+2,y) for x,y in points],'#85978a',2)
        layer.line(points,'#293f3d',3)
    # Expose the rough aggregate in the frontal fracture, not a second face.
    stop = len(edge)-1 if hanging else len(edge)-2
    broken = edge[1:stop]
    rng = Random(712 if hanging else 517)
    # Subdivide the broken outline into small irregular chips. Keep the
    # original endpoints and the unbroken vertical borders fixed.
    rough = [broken[0]]
    for a,b in zip(broken,broken[1:]):
        dx,dy=b[0]-a[0],b[1]-a[1]; length=hypot(dx,dy)
        count=max(1,round(length/6))
        for i in range(1,count):
            t=i/count; chip=rng.uniform(-2.0,2.0)
            rough.append((a[0]+dx*t-dy/length*chip,a[1]+dy*t+dx/length*chip))
        rough.append(b)
    edge=edge[:1]+rough+edge[stop:]
    for a, b in zip(broken, broken[1:]):
        length = hypot(b[0]-a[0], b[1]-a[1])
        if length > 100:
            continue
        for _ in range(max(2, round(length/3))):
            t = rng.random()
            x = a[0] + (b[0]-a[0])*t + rng.uniform(-3,3)
            y = a[1] + (b[1]-a[1])*t + rng.uniform(-3,3)
            r = rng.uniform(.65,2.4)
            layer.poly([(x-r,y),(x-.3*r,y-r),(x+r,y-.3*r),
                        (x+.4*r,y+r)],rng.choice(('#697c70','#899484','#a0a18b','#394e47')),None)
    # Fine secondary cracks run inward from the break.
    for a in broken[1:-1:2]:
        x,y=a; direction=-1 if hanging else 1
        q=[(x,y),(x+rng.uniform(-7,7),y+direction*9),
           (x+rng.uniform(-12,12),y+direction*20)]
        layer.line(q,'#30433f',.85)
    clip(c,layer,edge)


def ruined_pier_base(c):
    _fractured_pier(c,hanging=False)


def ruined_pier_hanging(c):
    _fractured_pier(c,hanging=True)


def mineral_edge(c):
    """A sparse mineral crust along a wet masonry edge in elevation."""
    rng=Random(827)
    # Wall is to the right of the wet edge. Flip for the opposite bank.
    for i in range(16):
        y=5+i*5.2+rng.uniform(-2,2)
        width=rng.uniform(3,10)*(1+.55*max(0,1-y/30))
        pts=[(0,y-2),(width*.6,y-4),(width,y-1),(width*.72,y+3),(0,y+4)]
        c.poly(pts,(115,143,128,165),None)
        c.line([(1,y-1),(width*.65,y-2)],(164,180,147,205),.9)
        if i%3==0:
            c.line([(width*.45,y+1),(width*.35,y+6),(width*.2,y+9)],(135,161,147,160),1.2)
    for _ in range(30):
        x=rng.uniform(1,20); y=rng.uniform(2,86)
        c.disk((x,y),rng.uniform(.35,1.3),rng.choice(((179,185,151,130),(96,126,113,150),(53,77,68,145))),None)


def masonry_wear(c):
    """Isolated cracks, discoloration and small lost corners, not a tile."""
    rng=Random(641)
    for x,y,r in ((18,18,12),(47,65,14),(66,25,8)):
        pts=[(x+rng.uniform(-r,r),y+rng.uniform(-r,r)) for _ in range(9)]
        # A soft irregular stain assembled from overlapping thin patches.
        for xx,yy in pts:
            c.oval((xx,yy),rng.uniform(2,6),rng.uniform(1,4),(44,68,62,54),None)
    for points in ([(12,0),(15,10),(9,20),(21,34),(18,43)],
                   [(80,47),(67,52),(59,67),(45,67),(38,82)],
                   [(59,67),(61,78),(57,92)]):
        c.line([(x+1,y+1) for x,y in points],(139,156,135,140),1.1)
        c.line(points,(32,54,49,205),1.5)
    for x,y in ((16,10),(67,52),(45,67),(21,34)):
        c.poly([(x-4,y),(x-2,y-3),(x+3,y-2),(x+5,y+2),(x,y+4)],(41,62,57,220),None)
        c.line([(x-3,y+2),(x,y+4),(x+4,y+2)],(128,150,132,170),.9)
    for _ in range(31):
        x=rng.uniform(4,76); y=rng.uniform(3,92)
        c.disk((x,y),rng.uniform(.35,1.25),(126,149,130,rng.randrange(45,125)),None)


PAINTERS={'noodle_cistern_cloister_tile': ((512,288),cloister),
          'noodle_cistern_sill': ((1280,400),sill),
          'noodle_cistern_gallery_shadow': ((512,168),gallery_shadow),
          'noodle_cistern_masonry_tile': ((32,32),masonry),
          'noodle_cistern_coping_tile': ((32,16),coping),
          'noodle_cistern_paving_tile': ((32,32),paving),
          'noodle_cistern_entrance_pier': ((144,864),entrance_pier),
          'noodle_cistern_entrance_lintel': ((128,96),entrance_lintel),
          'noodle_cistern_ruined_pier_base': ((144,320),ruined_pier_base),
          'noodle_cistern_ruined_pier_hanging': ((144,440),ruined_pier_hanging),
          'noodle_cistern_mineral_edge': ((24,88),mineral_edge),
          'noodle_cistern_masonry_wear': ((80,96),masonry_wear)}
SCENE_ASSETS={name:{'size':size} for name,(size,_) in PAINTERS.items()}


@lru_cache(maxsize=12)
def _frame(name,density):
    size,draw=PAINTERS[name];c=Canvas(size,super_scale=3*density);draw(c)
    image=c.image.resize(tuple(n*density for n in size),Image.Resampling.LANCZOS)
    # Full coverage is intentional and required for repeated terrain cells.
    if name in ('noodle_cistern_cloister_tile', 'noodle_cistern_masonry_tile', 'noodle_cistern_coping_tile',
                'noodle_cistern_paving_tile', 'noodle_cistern_entrance_pier',
                'noodle_cistern_entrance_lintel'):
        image.putalpha(Image.new('L',image.size,255))
    return image


def source_frame(target,row,index,density=1):
    if row!='idle' or index!=0 or density not in (1,2,3): raise ValueError('Tile has one idle frame')
    return _frame(target,density),PAINTERS[target][0]


ART={name:PropArt(size,lambda name=name:(_frame(name,1),),'stone') for name,(size,_) in PAINTERS.items()}
ROLES={name:'middle' for name in ART}
FOREGROUND = {name: partial(_frame, name) for name in (
    'noodle_cistern_masonry_tile', 'noodle_cistern_coping_tile',
    'noodle_cistern_mineral_edge', 'noodle_cistern_masonry_wear',
)}
TARGETS = targets(ART, foreground=FOREGROUND)
