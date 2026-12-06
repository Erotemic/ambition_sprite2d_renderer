"""Oiler changes into the look whose sheet owns ``transform``.

As with Hinter, the other look lends the frames before the change. Both
bodies remain the ordinary SVG rigs; the transient wardrobe is made from
independent cloth draws. The return is its own performance, not a reversed
explosion. The engine need only play the destination's existing transform row.
"""
from __future__ import annotations

from dataclasses import replace
from functools import lru_cache
import math

from PIL import Image, ImageDraw

from ...authoring import rigdoc
from ...authoring.rigdoc import RigDocument

# Both rigs are authored at the same nominal 105-unit height. The forms'
# catalog standing heights determine the relative size on the destination
# sheet. Keep the feet at the same anchor as the idle pose.
NORMAL_HEIGHT = 65.8
BUFF_HEIGHT = 88.0


def _target(buff):
    from . import oiler, oiler_buff
    return oiler_buff if buff else oiler


def _smooth(t):
    t = max(0., min(1., t))
    return t*t*(3-2*t)


def _keys(u, keys):
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if u <= b:
            t = _smooth((u-a)/(b-a))
            if isinstance(x, tuple):
                return tuple(i+(j-i)*t for i,j in zip(x,y))
            return x+(y-x)*t
    return keys[-1][1]


class _ScaledDocument(RigDocument):
    """Reuse the existing rig's supersampled part rasters during the growth.

    Only the scale and pose of each independently recorded part changes.
    In particular we do not rerasterize the whole SVG at every growth step.
    """
    def __init__(self, doc, factor):
        super().__init__(doc.data, source_path=doc.source_path)
        self.original = doc
        self.factor = factor

    def sprite_raster(self, part, S):
        base = self.original.sprite_raster(part, S)
        if base is None:
            return None
        key = (base.cache_key, self.factor)
        if key not in self._sprite_cache:
            f = self.factor
            image, pivot = rigdoc.scaled_sprite(base.image, base.pivot, f, f)
            radius = math.ceil(max(math.hypot(x-pivot[0], y-pivot[1])
                                   for x in (0,image.width) for y in (0,image.height)))+2
            padded = Image.new('RGBA',(2*radius,2*radius))
            padded.alpha_composite(image,(radius-round(pivot[0]),radius-round(pivot[1])))
            self._sprite_cache[key] = rigdoc.SpriteRaster(
                image, pivot, padded, radius, key, S*f, image.convert('RGBa'))
        return self._sprite_cache[key]


@lru_cache(maxsize=20)
def _scaled_document(buff, filename, factor):
    doc = _target(buff)._load_doc(filename)
    return doc if factor == 1.0 else _ScaledDocument(doc, factor)


def _body(buff, into_buff, mirrored, *, hands=None,
          face='knowing', crouch=0., size=1., idle=False):
    from . import oiler
    target = _target(buff)
    filename = 'oiler_three_quarter.rig.json' if idle else 'oiler_front.rig.json'
    if idle and mirrored:
        filename = oiler.LEFT_SIDE_OF[filename]
    doc = target._load_doc(filename)
    clip = 'idle' if idle else 'turnaround'
    params = doc.sample(clip, 0.)
    if not idle:
        params.update(root_y=crouch, torso=0., head=-2. if crouch else 0.)
        for key in oiler.FACES:
            params[f'face_{key}_vis'] = float(key == face)
        if hands:
            for side, sign in (('near',-1), ('far',1)):
                x,y,pitch = hands
                params[f'{side}_hand_x'] = sign*x
                params[f'{side}_hand_y'] = y+crouch
                params[f'{side}_hand_pitch'] = pitch if sign < 0 else 180-pitch
    world, params = doc.solve(clip, 0., sampled_channels=params)
    # Round only the visual size steps, not the IK. The destination body
    # always ends at exactly its own unscaled art.
    source_height = BUFF_HEIGHT if buff else NORMAL_HEIGHT
    dest_height = BUFF_HEIGHT if into_buff else NORMAL_HEIGHT
    factor = round(source_height/dest_height*size, 4)
    if factor != 1.:
        cx, gy = doc.frame['center_x'], doc.frame['ground_y']
        world = {k: replace(b, origin=(cx+(b.origin[0]-cx)*factor,
                                       gy+(b.origin[1]-gy)*factor),
                            length=b.length*factor)
                 for k,b in world.items()}
    scaled = _scaled_document(buff, filename, factor)
    image = scaled.render_at(clip, 0., solved=(world,params),
                             padding=(0,oiler.PAINT_PADDING_TOP,0,0))
    if idle and mirrored:
        image = rigdoc.mirrored_canvas(image)
    return image


@lru_cache(maxsize=1)
def _wardrobe():
    """The real front-view banyan and waistcoat from Oiler's normal rig."""
    doc = _target(False)._load_doc('oiler_front.rig.json')
    parts = {p['name']:p for p in doc.parts}
    gown = doc.sprite_raster(parts['gown'], 4.)
    vest = doc.sprite_raster(parts['vest'], 4.)
    split = round(gown.pivot[0])
    left = gown.image.crop((0,0,split,gown.image.height))
    right = gown.image.crop((split,0,gown.image.width,gown.image.height))
    return ((left,gown.pivot),
            (right,(gown.pivot[0]-split,gown.pivot[1])),
            (vest.image,vest.pivot))


@lru_cache(maxsize=12)
def _scrap(kind, variant):
    """Small frayed cloth strips, in Oiler's existing costume palette.

    A few purposeful pieces rather than a cloud of generic confetti. Each
    has a folded underside, torn edge and (on silk) a surviving gold facing.
    """
    # design coordinates at final sheet texel scale, then antialias
    w,h = {'silk':(23,49), 'linen':(15,26), 'vest':(19,28)}[kind]
    w += variant%2*4; h -= variant%3*3
    ink = '#1d1714'
    colors = {'silk':('#285e85','#183d59','#487da0'),
              'linen':('#ece6da','#c9c0ae','#faf7f0'),
              'vest':('#795234','#513721','#ae824d')}[kind]
    s=3; im=Image.new('RGBA',(w*s,h*s)); d=ImageDraw.Draw(im)
    def pts(ps):return [(round(x*w*s),round(y*h*s)) for x,y in ps]
    poly=[(.08,.11),(.48,.03),(.89,.18),(.81,.39),(.95,.52),(.72,.58),(.87,.80),
          (.59,.73),(.53,.96),(.34,.79),(.16,.91),(.24,.58),(.04,.38)]
    d.polygon(pts(poly),fill=colors[0]); d.line(pts(poly+[poly[0]]),fill=ink,width=4,joint='curve')
    d.polygon(pts([(.48,.04),(.89,.18),(.81,.39),(.72,.58),(.53,.96),(.56,.61),(.43,.36)]),fill=colors[1])
    d.line(pts([(.19,.2),(.33,.32),(.44,.53),(.33,.74)]),fill=colors[2],width=4,joint='curve')
    if kind=='silk':
        d.line(pts([(.10,.13),(.11,.37),(.26,.58),(.18,.86)]),fill='#d8a355',width=7,joint='curve')
        d.line(pts([(.12,.15),(.13,.37),(.28,.58)]),fill='#f5d49a',width=2)
    return im.resize((2*w,2*h),Image.Resampling.LANCZOS)


def _burst(canvas,u):
    """Ballistic cloth after the tear. Nothing remains on the upper body."""
    from . import oiler
    t=(u-.30)/.46
    if not 0 <= t < 1:return
    # The rig records supersampled parts then reduces them to fractional
    # frame positions. Record the wardrobe on that same grid.
    layer=Image.new('RGBA',(2*canvas.width,2*canvas.height))
    cy=2*(oiler.PAINT_PADDING_TOP+47)
    for k,(kind,sign,dy,speed,angle) in enumerate((
        ('silk',-1,14,78,-54),('silk',1,16,79,50),
        ('linen',-1,-23,63,-106),('linen',1,-24,56,100),
        ('vest',-1,30,56,-22),('vest',1,31,59,23),
        ('linen',1,2,82,160),('linen',-1,4,81,-140))):
        im=_scrap(kind,k%3)
        x=128+sign*(23+speed*(1-(1-t)**2))
        y=cy+dy-55*t+100*t*t+(k%3)*5*t
        a=1. if t<.50 else (1-t)/.50
        rigdoc.blit_rotated(layer,im,(im.width/2,im.height/2),(2*x,2*y),
                            angle+sign*t*160,a,part_name=f'cloth_torn_{k}')
    rigdoc.composite_canvas(canvas,rigdoc.downsampled_canvas(layer,canvas.size))


def _dress(canvas,u):
    """The full coat is brought onto the arms and shoulders. The panels
    wrap inward and the actual clothed rig takes over at the fit frame."""
    from . import oiler
    t=_smooth((u-.11)/.43)
    if not .11 <= u < .56:return
    left,right,vest=_wardrobe()
    layer=Image.new('RGBA',(2*canvas.width,2*canvas.height))
    # Fit to the normal form's torso joint, not an arbitrary screen position.
    doc=_target(False)._load_doc('oiler_front.rig.json')
    world,_=doc.solve('turnaround',0.)
    x,y=world['torso'].origin
    x*=2;y=2*(y+oiler.PAINT_PADDING_TOP)
    # The vest and linen come into place from below the hands. Then the two
    # real blue-and-gold panels swing around the shoulders and settle.
    if t>.35:
        im,p=vest
        a=_smooth((t-.35)/.5)
        rigdoc.blit_rotated(layer,im,p,(2*x,2*(y+24*(1-a))),0,a,
                            part_name='wardrobe_vest')
    for k,(sign,(im,p)) in enumerate(((-1,left),(1,right))):
        a=_smooth((u-.11)/.15)
        rigdoc.blit_rotated(layer,im,p,(2*(x+sign*(56*(1-t))),2*(y-31*(1-t))),
                            sign*(-24*(1-t)),a,
                            part_name=f'wardrobe_banyan_{k}')
    rigdoc.composite_canvas(canvas,rigdoc.downsampled_canvas(layer,canvas.size))


def render_frame(into_buff, i, n, mirrored=False):
    u=i/max(1,n-1)
    if i==0:
        return _body(not into_buff,into_buff,mirrored,idle=True)
    if i==n-1:
        return _body(into_buff,into_buff,mirrored,idle=True)
    # The front pose is authored, not mirrored: the failing eye stays on
    # his right. Only the three-quarter bookends use the left view.
    if into_buff:
        if u<.30:
            hands=_keys(u,[(0.,(12,-42,93)),(.12,(8,-57,4)),
                          (.23,(7,-65,-9)),(.30,(24,-58,15))])
            size=1.0 if u<.18 else 1.07
            return _body(False,True,mirrored,hands=hands,crouch=2.,size=size,face='stern')
        hands=_keys(u,[(.30,(44,-58,12)),(.39,(44,-72,-42)),(.52,(36,-86,-89)),
                      (.66,(36,-86,-89)),(.82,(30,-50,76)),
                      (1.,(23,-37,82))])
        size=.94 if u<.40 else 1.
        frame=_body(True,True,mirrored,hands=hands,size=size,face='stern' if u<.74 else 'knowing')
        _burst(frame,u)
        return frame
    if u<.56:
        hands=_keys(u,[(0.,(23,-37,82)),(.20,(37,-48,40)),
                      (.35,(41,-56,17)),(.48,(39,-54,32)),(.56,(33,-53,38))])
        size=_keys(u,[(0.,1.),(.11,1.),(.48,.77),(.56,.77)])
        size=round(size/.055)*.055 if .11<u<.48 else size
        frame=_body(True,False,mirrored,hands=hands,size=size,face='knowing')
        _dress(frame,u)
        return frame
    hands=_keys(u,[(.56,(25,-54,38)),(.72,(8,-64,10)),
                  (.84,(9,-58,35)),(1.,(12,-42,93))])
    return _body(False,False,mirrored,hands=hands,face='knowing')
