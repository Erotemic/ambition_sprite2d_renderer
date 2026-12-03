"""Reusable atmospheric and climate scenery, independent of biome identity.

All geometry uses normalized panel coordinates. Solid terrain follows the
ordinary source-card alpha contract. Only the atmosphere cards use partial
alpha; they are static veils behind play, not weather or visibility mechanics.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np

from ._scenery_canvas import SceneryCanvas
from .artkit import RGB, mix, scale, smoothstep
from .fantasy_landscape import LandscapeBrush, fir
from .forest_grove import _ground, _layer, _profile
from .mountain_pass import _massif


@dataclass(frozen=True)
class CloudStyle:
    sky: tuple[tuple[float, RGB], ...]
    shadow: RGB
    body: RGB
    highlight: RGB
    haze: RGB


@dataclass(frozen=True)
class SnowStyle:
    rock: RGB
    rock_shadow: RGB
    snow: RGB
    snow_shadow: RGB
    needles: RGB


@dataclass(frozen=True)
class DuneStyle:
    distant: RGB
    sunlit: RGB
    face: RGB
    shadow: RGB
    scrub: RGB


def _edge_weight(art):
    # Level shoulders keep both mirrored and ordinary tile seams continuous.
    return smoothstep(0., .075, art.u) * smoothstep(1., .925, art.u)


def cloud_deck(art, style: CloudStyle, *, base=.43, thickness=.20,
               turbulence=.065, density=.84, storm=False, distant_rain=0.):
    """Stratified cloud mass with variable lower edge and illuminated folds.

    The sky is opaque. `distant_rain` adds diffuse precipitation curtains
    within the sky, not individual screen-space rain particles.
    """
    layer=art.opaque(art.ramp(style.sky))
    edge=_edge_weight(art)
    n=art.noise('cloud bank',cells=5.,octaves=4,stretch=2.8)
    # Cloud underside is one continuous bank, with small hanging lobes.
    lower=base+turbulence*(n-.45)*edge
    cover=smoothstep(lower+.022,lower-.026,art.v)
    art.tint(layer,cover,style.body,density)
    lit=smoothstep(.43,.78,n)*edge*cover
    art.tint(layer,lit,style.highlight,.48 if storm else .67)
    shade=smoothstep(.54,.24,n)*edge*cover
    art.tint(layer,shade,style.shadow,.56 if storm else .29)
    # A darker shelf rolls underneath, leaving a soft bright horizon.
    depth=lower-art.v
    shelf=np.exp(-((depth-.025)/(.045 if storm else thickness*.31))**2)
    art.tint(layer,shelf*cover,style.shadow,.76 if storm else .31)
    upper=art.noise('upper billows',cells=7.,octaves=3,stretch=1.9)
    art.tint(layer,smoothstep(.53,.76,upper)*edge*cover*
             np.exp(-((depth-thickness*.58)/(thickness*.70))**2),style.highlight,.45)
    if distant_rain>0:
        # Tall diffuse streaks fade into the horizon, without baked drops.
        streaks=art.noise('precipitation columns',cells=4.,octaves=3,stretch=.28)
        under=smoothstep(lower-.008,lower+.055,art.v)*smoothstep(.73,.49,art.v)
        art.tint(layer,smoothstep(.30,.72,streaks)*under*edge,style.shadow,distant_rain)
    art.tint(layer,np.exp(-((art.v-.61)/.10)**2),style.haze,.24)
    art.grain(layer,'weather grain',.72)
    return layer


def sea_surface(art, sky, *, horizon=.60, water=(83,117,134),
                deep=(48,81,106), reflection=(169,190,190), ripples=260):
    """Add a level sea and short wind-driven crests to an existing sky.

    The horizon uses the established cove coordinate. Water and its own
    reflection stay on the sky plane, not a second drifting layer.
    """
    art.tint(sky,smoothstep(horizon-.004,horizon+.003,art.v),
             art.ramp([(0.,water),(horizon,water),(.81,deep),(1.,deep)]),1.)
    c=SceneryCanvas(art);rng=art.rand('open sea ripples')
    for _ in range(ripples):
        y=rng.uniform(horizon+.006,.91);depth=(y-horizon)/.31
        half=rng.uniform(.006,.032)*(.48+.76*depth)
        x=rng.uniform(.028+half,.972-half)
        col=mix(mix(water,deep,depth),reflection,rng.uniform(.17,.52)*(1-.38*depth))
        c.line([(x-half,y+.001),(x-half*.18,y),(x+half*.42,y+.0007),
                (x+half,y+.0015)],col,.0007+.0008*depth)
    return art.over(sky,c.layer())


def suspended_haze(art, colour: RGB, *, bands=((.61,.09,.34),),
                   drift=.025, stretch=4., density=1.):
    """Continuous semi-transparent fog with zero alpha outside its bands.

    Each band is (center height, half width, peak opacity). Band contours
    and density vary independently, with matching level tile shoulders.
    """
    edge=_edge_weight(art)
    noise=art.noise('haze variation',cells=4.,octaves=4,stretch=stretch)
    alpha=np.zeros_like(art.v)
    for i,(centre,half,opacity) in enumerate(bands):
        profile=centre+drift*edge*(.65*np.sin(math.tau*art.u*(1.5+i*.55)+i)
                                  +.35*np.sin(math.tau*art.u*4.2-i))
        mask=smoothstep(1.,.0,np.abs(art.v-profile)/half)
        amount=np.clip(opacity*density,0.,.85)*mask*(.78+edge*(noise-.5)*.44)
        alpha=1.-(1.-alpha)*(1.-amount)
    layer=art.blank();layer[:,:,:3]=colour;layer[:,:,3]=np.clip(alpha,0.,.85)
    return layer


def snowy_massifs(art, style: SnowStyle, *, crests, base=.67):
    """Folded alpine peaks reuse the existing mountain-plane painter.

    Each crest lies inside the panel. A continuous foothill strip provides
    matching edges. Broad shaded snowfields sit below the exposed rock ribs.
    """
    b=LandscapeBrush(art);rng=art.rand('alpine faces')
    for i,crest in enumerate(crests):
        _massif(b,rng,crest,.16+i*.22,mix(style.rock,style.rock_shadow,i*.17),style.snow)
        # Snow tongues follow the slope from below the summits into gullies.
        for j,(x,y) in enumerate(crest[1:-1],1):
            if y>crest[j-1][1] or y>crest[j+1][1] or y>.45:
                continue
            span=(crest[j+1][0]-crest[j-1][0])
            # Snow gathers in a broad, broken high bowl. Smaller tongues
            # follow the two flanks, and exposed rock ribs interrupt the
            # white face so the cap is not a detached vertical stripe.
            a,z=crest[j-1],crest[j+1]
            left=(x+(a[0]-x)*.72,y+(a[1]-y)*.70)
            right=(x+(z[0]-x)*.78,y+(z[1]-y)*.72)
            b.polygon([left,(x,y),right,(x+span*.32,y+.12),
                (x+span*.22,y+.095),(x+span*.31,y+.17),
                (x+span*.13,y+.13),(x+span*.05,y+.18),
                (x-span*.07,y+.11),(x-span*.22,y+.14),
                (x-span*.15,y+.065)],style.snow_shadow)
            b.polygon([left,(x,y),(x+span*.06,y+.07),(x+span*.05,y+.12),
                (x-span*.05,y+.09),(x-span*.15,y+.14),
                (x-span*.19,y+.085)],style.snow)
            b.line([(x+span*.11,y+.045),(x+span*.15,y+.09),
                    (x+span*.21,y+.115)],.0013,mix(style.snow_shadow,style.rock,.45))
    _ground(b,base,.035,1.2,(style.snow_shadow,mix(style.snow_shadow,style.rock,.24),style.rock,style.rock_shadow))
    return _layer(b)


def snowy_woodland(art, style: SnowStyle, *, count=24, height=(.15,.28),
                   ground=.65, distant=False, snow_cover=.8):
    """Snow-laden conifers use the shared fir bough geometry."""
    b=LandscapeBrush(art);rng=art.rand('snow stand')
    surface=_ground(b,ground,.032,.8,(style.snow,style.snow_shadow,
                         mix(style.snow_shadow,style.rock,.25),style.rock))
    # Plant in small uneven groups, leaving gaps for more distant scenery.
    for i in range(count):
        h=rng.uniform(*height)
        x=.10+.80*(i+.5+rng.uniform(-.32,.32))/count
        if x<.075+h*.26 or x>.925-h*.26:
            continue
        foot=surface(x)+rng.uniform(.005,.045)
        col=scale(style.needles,rng.uniform(.89,1.09))
        fir(b,rng,x,foot,h,col,not distant,snow=style.snow,snow_cover=snow_cover)
    # Irregular drifts wrap trunks and roots, rather than floating caps.
    for i in range(22 if not distant else 10):
        x=rng.uniform(.09,.91);y=surface(x)+rng.uniform(.024,.125)
        w=rng.uniform(.012,.045);d=rng.uniform(.004,.012)
        b.polygon([(x-w,y),(x-w*.45,y-d*.7),(x+w*.18,y-d),(x+w,y),
                   (x+w*.42,y+d*.45),(x-w*.35,y+d*.20)],mix(style.snow,style.snow_shadow,.42))
    return _layer(b)


def snowdrift_banks(art, style: SnowStyle, *, base=.61, rocks=10):
    """Rolling snow with dark exposed stone and curved drift lips."""
    b=LandscapeBrush(art);rng=art.rand('drift banks')
    surface=_ground(b,base,.048,3.4,(style.snow,style.snow_shadow,
                          mix(style.snow_shadow,style.snow,.38),style.snow_shadow))
    for i in range(rocks):
        x=.095+.81*(i+.5+rng.uniform(-.24,.24))/rocks
        y=surface(x)+rng.uniform(.005,.07);w=rng.uniform(.018,.043);h=rng.uniform(.018,.050)
        p=[(x-w,y),(x-w*.73,y-h*.57),(x-w*.18,y-h),(x+w*.45,y-h*.83),
           (x+w,y-h*.30),(x+w*.80,y+h*.18)]
        b.polygon(p,style.rock);b.polygon([p[2],p[3],p[4],p[5],(x,y)],style.rock_shadow)
        b.polygon([p[1],p[2],p[3],(x+w*.63,y-h*.59),(x+w*.07,y-h*.66),
                   (x-w*.12,y-h*.38)],style.snow)
    for i in range(26):
        x=rng.uniform(.08,.92);y=surface(x)+rng.uniform(.038,.18)
        w=rng.uniform(.014,.045)
        b.line([(x-w,y+.004),(x-w*.35,y-.004),(x+w*.35,y-.005),(x+w,y+.001)],.0018,style.snow_shadow)
    return _layer(b)


def dune_sea(art, style: DuneStyle, *, layers=4, base=.57, relief=.07):
    """Wind-sculpted slopes with long crests and curved slip faces."""
    c=SceneryCanvas(art);rng=art.rand('dune profiles');xs=np.linspace(0.,1.,481)
    envelope=np.sin(math.pi*xs)**2
    for i in range(layers):
        base_y=base+i*.051
        hills=np.zeros_like(xs)
        for j in range(3):
            centre=.16+j*.30+rng.uniform(-.045,.045)
            width=rng.uniform(.14,.22)
            # The gentle windward side is much broader than the lee side.
            side=np.where(xs<centre,width,width*.40)
            hills=np.maximum(hills,rng.uniform(.64,1.23)*np.exp(-((xs-centre)/side)**2))
        line=base_y-relief*(1+.10*i)*hills*envelope
        col=mix(style.distant,style.sunlit,(i+1)/layers)
        c.poly([*zip(xs,line),(1.,1.),(0.,1.)],col)
        lee=line+.009+.032*hills*envelope
        c.poly([*zip(xs,lee),(1.,1.),(0.,1.)],mix(col,style.face,.66))
        # Interrupted fine ripples follow the slope, never a tiled stripe
        # across the whole scene. A small clear shoulder preserves the seam.
        for _ in range(30):
            x=rng.uniform(.07,.93);w=rng.uniform(.012,.045)
            xx=np.linspace(x-w,x+w,12);yy=np.interp(xx,xs,lee)+rng.uniform(.013,.055)
            c.line(list(zip(xx,yy)),mix(col,style.shadow,.28),.0011)
    return c.layer()


def dry_scrub(art, style: DuneStyle, *, base=.63, clusters=14):
    """Low wind-combed sand, dry grasses and branching scrub."""
    b=LandscapeBrush(art);rng=art.rand('dry scrub')
    surface=_ground(b,base,.035,2.1,(style.sunlit,style.face,mix(style.face,style.shadow,.36),style.face))
    for i in range(clusters):
        x=.09+.82*(i+.5+rng.uniform(-.3,.3))/clusters;y=surface(x)+rng.uniform(.008,.06)
        h=rng.uniform(.034,.095);w=h*.36
        for k in range(8):
            dx=rng.uniform(-w,w);dy=rng.uniform(.42,1.)*h
            tip=(x+dx+h*.21,y-dy);mid=(x+dx*.44,y-dy*.51)
            b.line([(x,y),mid,tip],.0017,scale(style.scrub,rng.uniform(.86,1.07)))
            if k%2==0:
                b.line([mid,(mid[0]+w*.24,mid[1]-dy*.25)],.0011,mix(style.scrub,style.sunlit,.36))
            for j in range(3):
                t=.55+.17*j;px=mid[0]+(tip[0]-mid[0])*t;py=mid[1]+(tip[1]-mid[1])*t
                b.polygon([(px,py),(px+h*.085,py-h*.035),(px+h*.045,py+h*.017)],mix(style.scrub,style.sunlit,.22))
        b.ellipse(x+h*.17,y+.006,w*1.20,.008,mix(style.face,style.shadow,.37))
    return _layer(b)
