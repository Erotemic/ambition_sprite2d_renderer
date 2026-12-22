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

from PIL import Image, ImageChops, ImageDraw, ImageFilter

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


# The return has two distinct beats. No wardrobe appears until both the
# height and body mass have settled, with a brief bare-chested hold.
_SHRINK_END = .43
_DRESS_START = .55
_DRESS_END = .86
_MANIFOLD_LOCK = .50


@lru_cache(maxsize=1)
def _return_rigs():
    giant = _target(True)._load_doc('oiler_front.rig.json')
    normal = _target(False)._load_doc('oiler_front.rig.json')
    gw, gp = giant.solve('turnaround', 0.)
    nw, _ = normal.solve('turnaround', 0.)
    # The giant's torso is bound at his belt, the normal one at mid-chest.
    # Keep the bare torso's waist binding attached to the destination pelvis.
    bare = dict(nw)
    x,y = nw['pelvis'].origin
    waist_offset = gw['torso'].origin[1]-gw['pelvis'].origin[1]
    bare['torso'] = replace(nw['torso'],origin=(x,y+waist_offset))
    return giant,normal,gw,gp,nw,bare


@lru_cache(maxsize=64)
def _upright_part(name):
    """Align a limb to its long axis once for stretching along the bone."""
    giant,*_ = _return_rigs()
    part = next(p for p in giant.parts if p['name']==name)
    raster = giant.sprite_raster(part,4.)
    return rigdoc._rotate_bounded(raster.image,raster.pivot,
                                 90.-float(part['rest_angle']),
                                 Image.Resampling.BICUBIC)


def _morph_pose(gw,nw,t,center,ground):
    """Interpolate joint positions, with the feet anchored to the floor."""
    big = BUFF_HEIGHT/NORMAL_HEIGHT
    world = {}
    for name,src in gw.items():
        dst = nw[name]
        x,y = src.origin
        start = (center+(x-center)*big,ground+(y-ground)*big)
        origin = tuple(a+(b-a)*t for a,b in zip(start,dst.origin))
        world[name] = replace(src,origin=origin)
    # Derive the limb angle and length from the moving endpoints to keep
    # elbows and knees connected throughout the change in proportions.
    for side in ('near','far'):
        for chain in (('arm_u','arm_l','arm_hand'),('leg_u','leg_l','leg_foot')):
            for a,b in zip(chain,chain[1:]):
                name,tip = f'{side}_{a}',f'{side}_{b}'
                x,y = world[name].origin
                tx,ty = world[tip].origin
                world[name] = replace(world[name],angle=math.degrees(math.atan2(ty-y,tx-x)),
                                      length=math.hypot(tx-x,ty-y))
            name = f'{side}_{chain[-1]}'
            src,dst = gw[name],nw[name]
            world[name] = replace(world[name],angle=src.angle+t*rigdoc.normalize_degrees(dst.angle-src.angle))
    return world


def _bare_draws(u):
    """Retain the accepted opaque body shrink."""
    giant,normal,gw,gp,nw,bare = _return_rigs()
    fr = normal.frame
    S = 4.
    t = _smooth(u/_SHRINK_END)
    world = _morph_pose(gw,bare,t,fr['center_x'],fr['ground_y'])
    big = BUFF_HEIGHT/NORMAL_HEIGHT
    shoulder_ratio = (nw['far_arm_u'].origin[0]-nw['near_arm_u'].origin[0])/(gw['far_arm_u'].origin[0]-gw['near_arm_u'].origin[0])
    torso_ratio = (bare['torso'].origin[1]-nw['head'].origin[1])/(gw['torso'].origin[1]-gw['head'].origin[1])
    head_ratio = normal.svg_source['scale']/giant.svg_source['scale']
    def blend(end): return big+(end-big)*t
    draws=[]
    for part in rigdoc.visible_parts(giant.parts,giant.features):
        name,bone = part['name'],part['bone']
        alpha = rigdoc.part_channel_opacity(part,gp)
        if alpha<=.01: continue
        b = world[bone]
        source = giant.sprite_raster(part,S)
        raster,pivot = source.image,source.pivot
        angle = b.angle-float(part['rest_angle'])
        if bone=='head':
            sx=sy=blend(head_ratio)
        elif bone=='torso':
            sx=blend(.76 if name=='neck' else shoulder_ratio*1.04)
            sy=blend(torso_ratio)
        elif bone=='pelvis':
            sx,sy=blend(.58),blend(.82)
        elif bone.endswith(('arm_u','arm_l','leg_u','leg_l')):
            raster,pivot = _upright_part(name)
            angle=b.angle-90.
            sy=b.length/gw[bone].length
            sx=blend(.46 if 'arm_u' in bone else .56 if 'arm_l' in bone else .55)
        elif bone.endswith('arm_hand'):
            sx=sy=blend(.78)
        else:
            sx,sy=blend(.75),blend(.92)
        if alpha>.01:
            draws.append((part['z'],f'return_bare_{name}',raster,pivot,b.origin,angle,alpha,sx,sy))
    return draws


@lru_cache(maxsize=1)
def _dressed_draws():
    """Exact normal front pose, with each garment in its final position."""
    _,normal,_,_,nw,_ = _return_rigs()
    _,params=normal.solve('turnaround',0.)
    draws=[]
    for part in rigdoc.visible_parts(normal.parts,normal.features):
        alpha=rigdoc.part_channel_opacity(part,params)
        if alpha<=.01:continue
        source=normal.sprite_raster(part,4.)
        b=nw[part['bone']]
        draws.append((part['z'],f"return_dressed_{part['name']}",source.image,
                      source.pivot,b.origin,b.angle-float(part['rest_angle']),alpha,1.,1.))
    return draws


def _paint_draws(canvas,draws,pad):
    for _,name,raster,pivot,(x,y),angle,alpha,sx,sy in sorted(draws,key=lambda d:d[0]):
        rigdoc.blit_rotated(canvas,raster,pivot,(x*4.,(y+pad)*4.),angle,alpha,
                            scale_x=round(sx,4),scale_y=round(sy,4),part_name=name)


@lru_cache(maxsize=1)
def _wardrobe_outline():
    """Fit a continuous surface to the actual wardrobe/body outlines, as Hinter does.

    Input canvases really paint even during part-first recording. The wearer
    and garments still publish as their independent rig parts.
    """
    from . import oiler
    _,normal,*_=_return_rigs()
    fr=normal.frame
    pad=oiler.PAINT_PADDING_TOP
    size=(int(fr['width']*4),int((fr['height']+pad)*4))
    field=rigdoc.raster_input_canvas(size)
    protected=rigdoc.raster_input_canvas(size)
    for draws in (_bare_draws(_SHRINK_END),_dressed_draws()):
        for draw in draws:
            name=draw[1].removeprefix('return_bare_').removeprefix('return_dressed_')
            if name in {'wrap_back','head','sunglasses','blink','talk_mouth'} or name.startswith('face_'):
                _paint_draws(protected,[draw],pad)
            elif not (name.endswith('_hand') or name=='neck'):
                _paint_draws(field,[draw],pad)
    body=field.getchannel('A').point(lambda v:255 if v>56 else 0)
    head=protected.getchannel('A').point(lambda v:255 if v>40 else 0)
    return body,head


def _manifold_surface(p):
    """Continuous glowing sheath: fit, opaque lock, then reveal the outfit."""
    body,head=_wardrobe_outline()
    fit=_smooth(p/_MANIFOLD_LOCK)
    loose=22.*(1.-fit)**1.5
    if loose>.6:
        shell=body.filter(ImageFilter.GaussianBlur(loose)).point(lambda v:255 if v>40 else 0)
        shell=ImageChops.lighter(shell,body)
    else:
        shell=body.copy()
    shell=ImageChops.subtract(shell,head)
    box=body.getbbox()
    size=body.size
    glow=Image.new('RGBA',size)
    def lay(color,mask,strength=1.):
        layer=Image.new('RGBA',size,color+(255,))
        layer.putalpha(mask.point(lambda v:round(v*max(0.,min(1.,strength)))))
        glow.alpha_composite(layer)
    reveal=max(0.,min(1.,(p-_MANIFOLD_LOCK)/(1.-_MANIFOLD_LOCK)))
    if reveal>0.:
        y0,y1=box[1],box[3]
        front=y0+(y1-y0+48)*reveal-24
        sweep=Image.new('L',size)
        band=Image.new('L',size)
        d,bd=ImageDraw.Draw(sweep),ImageDraw.Draw(band)
        for y in range(max(0,y0-36),min(size[1],y1+36)):
            d.line((0,y,size[0],y),fill=round(255*max(0.,min(1.,(y-front+9)/18.))))
            bd.line((0,y,size[0],y),fill=round(255*math.exp(-((y-front)/11.)**2)))
        shell=ImageChops.multiply(shell,sweep)
        wave=ImageChops.multiply(body,band)
    else:
        wave=None
    strength=_smooth(p/.20)
    solid=min(1.,.22+.85*fit) if p<_MANIFOLD_LOCK else 1.
    halo=ImageChops.subtract(shell.filter(ImageFilter.GaussianBlur(12.)),head)
    lay((88,218,239),halo,.86*strength)
    lay((191,248,255),shell,strength*solid)
    inner=shell.filter(ImageFilter.MinFilter(9))
    rim=ImageChops.subtract(shell,inner)
    lay((92,203,229),rim,.93*strength)
    lay((255,255,236),ImageChops.subtract(shell,shell.filter(ImageFilter.MinFilter(3))),strength)
    # Fine fitting grid disappears at the lock, leaving a uniform material.
    if p<_MANIFOLD_LOCK:
        grid=Image.new('L',size)
        d=ImageDraw.Draw(grid)
        for x in range(box[0],box[2]+24,24):
            d.line((x,box[1]-24,x,box[3]+24),fill=150,width=2)
        for y in range(box[1],box[3]+24,24):
            d.line((box[0]-24,y,box[2]+24,y),fill=150,width=2)
        lay((46,157,195),ImageChops.multiply(grid,inner),.50*strength*(1.-fit))
    flash=max(0.,1.-abs(p-_MANIFOLD_LOCK)/.21)
    lay((255,255,242),shell,flash*.95)
    if wave is not None:lay((255,255,245),wave,.95)
    return glow


def _return_frame(u):
    from . import oiler
    _,normal,*_=_return_rigs()
    fr=normal.frame
    pad=oiler.PAINT_PADDING_TOP
    canvas=Image.new('RGBA',(int(fr['width']*4),int((fr['height']+pad)*4)))
    p=max(0.,min(1.,(u-_DRESS_START)/(_DRESS_END-_DRESS_START)))
    _paint_draws(canvas,_bare_draws(u) if p<_MANIFOLD_LOCK else _dressed_draws(),pad)
    if 0.<p<1.:
        effect=_manifold_surface(p)
        box=effect.getbbox()
        if box:
            rigdoc.blit_rotated(canvas,effect.crop(box),(0.,0.),(box[0],box[1]),0.,
                                part_name='wardrobe_manifold')
    return rigdoc.downsampled_canvas(canvas,(int(fr['width']*2),int((fr['height']+pad)*2)))


def _power_pressure(frame, u):
    """Transient pressure art, recorded as a separate flipbook part.

    The effect shares the destination frame clock and does not change the
    wardrobe, form transition or combat mechanics. The center stays clear.
    """
    from ..props import oiler_cast_vfx as fx
    from . import oiler
    if not 0.06 < u < 0.88:
        return
    if u < .30:
        row, p = 'max_power_compression', (u-.06)/.24
    else:
        row, p = 'max_power_release', (u-.30)/.58
    n=next(n for name,n,ms in fx.ROWS if name==row)
    i=min(n-2,max(0,round(p*(n-1))))
    layer=fx.render_frame(row,i,n)
    # The body uses subpixel placement. Keep the pressure ring on its own layer.
    layer, pivot = rigdoc.scaled_sprite(layer, fx.ORIGIN, 1.83, 1.83)
    dest = round(frame.width/2 - pivot[0]), round(2*(oiler.PAINT_PADDING_TOP+64) - pivot[1])
    rigdoc.composite_layer(frame, layer, dest, name="max_power_pressure")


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
            frame=_body(False,True,mirrored,hands=hands,crouch=2.,size=size,face='stern')
            _power_pressure(frame,u)
            return frame
        hands=_keys(u,[(.30,(44,-58,12)),(.39,(44,-72,-42)),(.52,(36,-86,-89)),
                      (.66,(36,-86,-89)),(.82,(30,-50,76)),
                      (1.,(23,-37,82))])
        size=.94 if u<.40 else 1.
        frame=_body(True,True,mirrored,hands=hands,size=size,face='stern' if u<.74 else 'knowing')
        _power_pressure(frame,u)
        _burst(frame,u)
        return frame
    if u < _DRESS_END:
        return _return_frame(u)
    # Fully dressed: a small collar adjustment and the exact normal idle.
    hands=_keys(u,[(_DRESS_END,(12,-42,93)),(.90,(8,-64,10)),
                  (.96,(10,-56,45)),(1.,(12,-42,93))])
    return _body(False,False,mirrored,hands=hands,face='knowing')
