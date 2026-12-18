"""Fia: standalone, hand-authored vector head study.

No chargen, rig, raster source, or third-party dependency is required to emit
SVG. Coordinates are drawn in a 380 x 320 art space, with a neck attachment at
(185, 284). Each direction has its own contours. Named layers are deliberately
separate so a later compositor can attach the head and ponytail independently.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, replace
from html import escape
from pathlib import Path

SIZE = 320
ART_WIDTH = 380
NECK = (185, 284)

@dataclass(frozen=True)
class Palette:
    ink: str = '#33231e'
    skin: str = '#e5a579'
    shade: str = '#bc7959'
    deep: str = '#9e5945'
    light: str = '#f0b78b'
    blush: str = '#cf8664'
    mouth: str = '#874839'
    lip: str = '#c4785d'
    hair: str = '#4a2b20'
    hair_dark: str = '#2e1b18'
    hair_mid: str = '#633a28'
    hair_light: str = '#855139'
    lock: str = '#4a2b20'
    lock_shade: str = '#633a28'
    cloth: str = '#a63d35'
    cloth_dark: str = '#702820'
    cloth_light: str = '#c75a47'
    stitch: str = '#e5a084'
    sclera: str = '#fff3dd'
    iris: str = '#755039'
    pupil: str = '#2b1b17'
    freckle: str = '#a26046'
    void: bool = False
    descent: bool = False

NORMAL = Palette()
TOUCHED = replace(NORMAL, lock='#f5eddf', lock_shade='#c6b9a8')
VOID = replace(NORMAL, ink='#f2f2f2', skin='#080808', shade='#171717',
               deep='#292929', light='#1b1b1b', blush='#101010', mouth='#929292',
               lip='#444444', hair='#090909', hair_dark='#030303',
               hair_mid='#252525', hair_light='#eeeeee', lock='#f7f7f7',
               lock_shade='#bcbcbc', cloth='#e8e8e8', cloth_dark='#464646',
               cloth_light='#ffffff', stitch='#b8b8b8', sclera='#ffffff',
               iris='#ffffff', pupil='#ffffff', freckle='none', void=True)
DESCENT = replace(VOID, descent=True)
LOOKS = {'normal': NORMAL, 'touched': TOUCHED, 'void': VOID, 'descent': DESCENT}

class Drawing:
    """Minimal SVG vocabulary. Explicit cubic paths are the art source."""
    def __init__(self, prefix: str = 'fia') -> None:
        self.prefix = prefix
        self.items: list[str] = []
        self.defs: list[str] = []

    def layer(self, name: str) -> None:
        self.items.append(f'<g data-part="{escape(name)}">')

    def end(self) -> None:
        self.items.append('</g>')

    def path(self, d: str, fill: str = 'none', stroke: str = 'none',
             width: float = 1.5, extra: str = '') -> None:
        self.items.append(f'<path d="{d}" fill="{fill}" stroke="{stroke}" '
                          f'stroke-width="{width}" stroke-linecap="round" '
                          f'stroke-linejoin="round" {extra}/>')

    def ellipse(self, x: float, y: float, rx: float, ry: float, fill: str,
                stroke: str = 'none', width: float = 1) -> None:
        self.items.append(f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" '
                          f'fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>')

    def clip(self, name: str, d: str) -> str:
        key = f'{self.prefix}-{name}'
        self.defs.append(f'<clipPath id="{key}"><path d="{d}"/></clipPath>')
        return key

    def begin_clip(self, key: str) -> None:
        self.items.append(f'<g clip-path="url(#{key})">')

    def group(self, transform: str, extra: str = '') -> None:
        self.items.append(f'<g transform="{transform}" {extra}>')

    def fragment(self) -> str:
        return '<defs>' + ''.join(self.defs) + '</defs>\n' + '\n'.join(self.items)


def hair_ink(p: Palette) -> str:
    return '#f2f2f2' if p.void else p.ink


def shape(d: Drawing, path: str, fill: str, ink: str, width: float = 2.3) -> None:
    d.path(path, fill, ink, width)


def strand(d: Drawing, path: str, p: Palette, fill: str | None = None) -> None:
    shape(d, path, fill or p.hair, hair_ink(p), 1.55)


def stitch(d: Drawing, path: str, p: Palette) -> None:
    d.path(path, stroke=p.stitch, width=1.1, extra='stroke-dasharray="3.3 4"')


@dataclass(frozen=True)
class EyeShape:
    left: tuple[float, float]
    right: tuple[float, float]
    upper: str
    lower: str
    lashes: str
    crease: str
    iris_x: float
    iris_width: float
    width_scale: float = 1


EYE_SHAPES = {
    'front': EyeShape(
        (-17, -1.5), (16, 1),
        'C-10 -6.7 0 -6.4 7 -4.9 Q12 -3.7',
        'C8 4.6 -7 5.6',
        'C11 -5.1 4 -8.5 -5.8 -8.2 Q-12.7 -8',
        'M-10 -10 Q0 -12 8 -9', 0, 7.3),
    'near': EyeShape(
        (-18, -1.4), (16, 1),
        'C-10 -7.0 0 -6.9 8 -5.1 Q13 -3.7',
        'C7 4.9 -9 5.0',
        'C10 -5.4 3 -8.5 -6.8 -8.4 Q-13.4 -8',
        'M-11 -10 Q0 -12 9 -9', 2, 7.0, width_scale=.84),
    'far': EyeShape(
        (-10, 0.8), (10, -1.1),
        'C-6 -5.2 1 -6.5 5 -4.8 Q8 -3.6',
        'C6 3.3 -4 4.8',
        'C8 -5.2 4 -7.8 0 -7.5 Q-6 -6.6',
        'M-4 -8 Q1 -10 6 -8', 1.15, 4.5, width_scale=1.13),
    'side': EyeShape(
        (-13, 0.3), (11, 0.4),
        'C-7 -2.7 -1 -7 5 -5.7 Q9 -4.8',
        'C7 4.5 -2 4.9',
        'C8 -7.2 5 -8.8 -1.5 -7.1 Q-8 -5.1',
        'M-6 -8 Q2 -11 7 -9', 4.5, 3.6),
}


def eye(d: Drawing, p: Palette, name: str, x: float, y: float, kind: str,
        *, mirror: int = 1, nose: int = 1) -> None:
    drawing = EYE_SHAPES[kind]
    left = ' '.join(map(str, drawing.left))
    right = ' '.join(map(str, drawing.right))
    upper = f'M{left} {drawing.upper} {right}'
    lower = f'{drawing.lower} {left}'
    outline = f'{upper} {lower} Z'
    closed = f'M{left} Q0 4 {right}'
    gaze_range = mirror * (drawing.right[0] - drawing.left[0]) / 8
    transform = f'translate({x} {y}) scale({mirror * drawing.width_scale} 1)'
    d.group(transform,
            f'data-eye-gaze-x="{gaze_range}" data-eye-nose="{nose}" data-eye-closed="{closed}"')
    if p.void:
        d.path(outline, '#ffffff')
        for width, opacity in ((6.0, .065), (3.5, .15), (1.6, .32)):
            d.path(outline, 'none', '#ffffff', width, extra=f'opacity="{opacity}"')
        d.path(outline, '#ffffff')
        d.end()
        return
    d.path(outline, '#f4e2cc')
    key = d.clip(name, outline)
    d.begin_clip(key)
    d.path('M-22 -10 L22 -10 L22 -1.2 Q0 -5.5 -22 1 Z', '#ceb19f')
    ix, rx = drawing.iris_x, drawing.iris_width
    d.ellipse(ix, -1.4, rx, 7.6, p.iris, p.pupil, 0.8)
    d.ellipse(ix, 2.0, rx * .75, 3.2, '#a7754e')
    d.ellipse(ix, -1.6, rx * .56, 5.1, p.pupil)
    d.ellipse(ix - 1.6 * mirror, -3.3, 1.1, 1.0, '#fff3dd')
    d.end()
    d.path(f'M{right} {lower}', stroke=p.deep, width=1.0)
    d.path(f'{upper} {drawing.lashes} {left} Z', p.ink, p.ink, width=0.9)
    d.path(drawing.crease, stroke=p.shade, width=1.0)
    d.end()


def freckles(d: Drawing, p: Palette, pts: tuple[tuple[float,float], ...]) -> None:
    if not p.void:
        for i, (x, y) in enumerate(pts):
            r = (0.5, 0.75, 0.6, 0.7)[i % 4]
            d.ellipse(x,y,r,r*0.78,p.freckle)


def ear(d: Drawing, p: Palette, outer: str, inner: str, fold: str) -> None:
    shape(d, outer, p.skin, p.ink, 2.05)
    d.path(inner, p.shade)
    d.path(fold, stroke=p.deep, width=1.6)


def void_ponytail(d: Drawing, p: Palette, view: str) -> None:
    """One bound hair mass, five swept locks. Coordinates relative to the
    existing ponytail root; the motion rig never needs a new attachment."""
    roots = {'front': (180,77), 'front_3q': (160,89), 'side': (160,88),
             'back_3q': (190,86), 'back': (185,86)}
    x,y=roots[view]
    wide = 0.84 if view in ('front','back') else 1.0
    # Descent is a true visual variant, not a new skeleton. Lengthen the
    # fan around its root while keeping the same attachment.
    length = 1.30 if p.descent else 1.0
    d.layer('ponytail')
    d.group(f'translate({x} {y}) scale({wide*length} {length})')
    locks = (
      ('M10 10 C-13 4 -31 -21 -64 -43 C-91 -61 -117 -49 -148 -57 C-116 -66 -116 -95 -77 -96 C-36 -96 -5 -56 10 10 Z',
       'M-145 -57 C-112 -78 -96 -90 -74 -87 C-37 -83 -15 -44 -2 -11 C-33 -54 -65 -76 -97 -67 Q-125 -55 -145 -57 Z'),
      ('M10 6 C-10 -25 -15 -69 -39 -90 C-49 -100 -65 -103 -81 -108 C-42 -120 -12 -108 9 -86 C29 -61 21 -18 10 6 Z',
       'M-75 -109 C-44 -116 -19 -99 -6 -81 C14 -48 10 -26 9 -13 C3 -48 -18 -98 -75 -109 Z'),
      ('M9 9 C-14 -8 -42 -44 -80 -36 C-116 -29 -135 -5 -158 -12 C-127 -15 -124 -54 -91 -65 C-41 -80 -6 -39 9 9 Z',
       'M-155 -12 C-130 -30 -123 -48 -90 -55 C-54 -63 -27 -36 -15 -15 C-58 -48 -83 -49 -115 -31 Q-135 -15 -155 -12 Z'),
      ('M7 15 C-16 3 -45 -15 -69 2 C-91 20 -103 45 -136 49 C-113 36 -117 10 -97 -9 C-61 -45 -17 -30 7 15 Z',
       'M-132 47 C-109 23 -103 3 -82 -9 C-46 -31 -16 -10 -4 5 C-38 -18 -63 -5 -89 14 Q-113 42 -132 47 Z'),
      ('M14 9 C4 0 -10 -11 -32 2 C-52 14 -57 41 -82 62 C-70 37 -88 22 -69 -2 C-47 -29 -5 -24 14 9 Z',
       'M-79 57 C-70 28 -60 9 -38 -2 C-18 -11 -3 -4 6 8 C-15 -5 -38 9 -48 27 Q-64 51 -79 57 Z'),
    )
    for n,(outer,highlight) in enumerate(locks):
        shape(d,outer,p.hair if n%2==0 else p.hair_dark,'#eeeeee',2.25)
        d.path(highlight, '#ffffff' if n in (1,2) or p.descent else '#666666')
    # A long returning lock on Descent, connected to the same root.
    if p.descent:
        shape(d,'M7 8 C-17 -6 -44 14 -44 39 C-47 62 -62 86 -95 91 C-75 72 -77 43 -62 18 C-43 -11 -14 -19 7 8 Z','#090909','#ffffff',2.3)
        d.path('M-92 89 C-69 62 -66 43 -52 24 C-33 0 -10 -8 3 6 C-20 2 -42 26 -50 47 Q-60 82 -92 89 Z','#ffffff')
    d.end(); d.end()


def ponytail_3q(d: Drawing, p: Palette) -> None:
    if p.void:
        void_ponytail(d,p,'front_3q')
        return
    d.layer('ponytail')
    # The silhouette comprises long, tapered, folded locks, not a spiky blob.
    strand(d, 'M149 120 C112 133 89 163 59 156 C73 146 78 131 74 119 C48 128 29 124 17 112 C47 111 58 96 61 82 C36 87 20 89 9 82 C42 72 45 46 72 34 C94 23 114 25 130 39 C125 25 110 18 99 17 C126 9 148 24 159 43 C183 53 187 78 171 105 Z', p)
    strand(d, 'M152 76 C136 32 91 22 61 46 C42 62 32 76 9 82 C41 87 67 72 84 58 C106 41 134 48 152 76 Z', p, p.hair_mid)
    d.path('M48 60 C75 31 107 31 127 48 C96 39 73 50 48 60 Z', p.hair_light)
    strand(d, 'M159 88 C132 54 99 57 76 77 C54 97 49 106 17 112 C49 125 79 106 96 90 C113 76 136 77 159 88 Z', p, p.hair)
    d.path('M55 98 C91 62 117 59 139 76 C113 68 89 84 55 98 Z',p.hair_mid)
    strand(d, 'M164 100 C136 82 112 89 94 109 C82 125 77 146 59 156 C97 157 113 134 125 118 C137 106 149 101 164 100 Z',p,p.hair_dark)
    d.path('M82 142 C104 113 120 99 145 99 C121 104 109 133 82 142 Z',p.hair_mid)
    d.path('M130 39 C147 56 153 70 151 83 M155 47 Q174 67 166 87', stroke=hair_ink(p), width=1.3)
    d.end()


def tie_3q(d: Drawing, p: Palette) -> None:
    d.layer('headband-tails')
    shape(d, 'M128 151 C119 158 107 186 95 211 L118 222 C128 199 136 177 136 159 Z', p.cloth_dark, hair_ink(p), 2)
    shape(d, 'M129 152 C124 167 120 190 117 219 L137 228 C145 202 140 173 138 158 Z', p.cloth, hair_ink(p), 2.1)
    d.path('M131 168 Q133 195 128 215', stroke=p.cloth_light, width=1.5)
    d.path('M119 168 Q113 192 106 209', stroke=p.cloth_light, width=1.3)
    shape(d, 'M122 145 Q133 142 140 151 L137 162 Q127 165 120 157 Z',p.cloth,hair_ink(p),1.7)
    d.path('M127 148 Q130 153 128 159 M134 149 L135 157',stroke=p.cloth_dark,width=1.2)
    d.end()


def face_3q(d: Drawing, p: Palette) -> None:
    d.layer('neck')
    shape(d, 'M151 204 C164 207 194 223 212 234 C208 255 212 273 220 284 L150 284 C164 267 163 240 151 204 Z',p.skin,p.ink,2.5)
    d.path('M153 207 Q174 225 211 235 Q209 246 211 252 C191 248 174 238 160 226 Z',p.deep)
    d.path('M179 252 Q181 267 174 281',stroke=p.shade,width=1.5)
    d.end()
    d.layer('face')
    face = ('M134 149 C138 117 163 100 199 100 C229 100 250 117 255 144 '
            'C258 157 255 166 256 174 C257 183 256 192 253.5 202 '
            'C250 218 243 232 235 237 Q228 241 218 238 '
            'C195 234 174 223 158 213 Q146 206 140 187 C132 176 130 164 134 149 Z')
    shape(d,face,p.skin,p.ink,2.8)
    clip = d.clip('face',face); d.begin_clip(clip)
    # One connected shadow follows the temple, ear and underside of the jaw.
    d.path('M134 128 C152 129 164 146 159 170 C155 188 164 206 180 218 C197 229 217 236 239 237 '
           'L242 246 L148 244 L125 199 Z',p.shade)
    d.path('M175 195 C184 190 200 186 218 191 Q202 198 184 201 Z',p.light, extra='opacity="0.38"')
    # The far cheek remains in the silhouette, rather than the nose or lips.
    d.path('M255 158 C252 171 250 179 252 187 Q255 198 249 213 C246 225 240 232 234 237 Q248 232 254 216 L263 176 Z',p.shade,extra='opacity="0.32"')
    # Nose relief: a continuous bridge from the inner orbital plane to the
    # near ala; the tip is an interior landmark at this yaw.
    d.path('M224 164 C230 171 228 178 227 184 C226 190 230 194 236 194 Q232 191 235 187 C231 182 233 174 230 168 Z',p.shade,extra='opacity="0.40"')
    d.path('M231 173 C234 180 238 184 242 187 Q245 189 242 190 Q237 191 234 187 C234 182 233 177 231 173 Z',p.light,extra='opacity="0.78"')
    d.path('M229 191 Q233 190 236 192 Q240 193 244 190 Q243 195 239 195 Q233 196 229 191 Z',p.shade,extra='opacity="0.44"')
    d.end()
    ear(d,p,'M154 176 C144 164 130 171 131 186 C132 199 141 210 152 203 Q158 199 157 191 Z',
        'M149 179 C141 173 135 179 137 187 Q139 196 146 198 Q143 192 149 188 Z',
        'M139 181 Q146 178 150 186 Q145 188 145 192')
    d.end()
    d.layer('eyes')
    d.begin_clip(clip)
    eye(d,p,'eye-near',201,170,'near')
    eye(d,p,'eye-far',239,170,'far',nose=-1)
    d.layer("brows")
    # Tapered brow silhouettes, with the far brow foreshortened by the turn.
    brow = p.hair_dark if not p.void else p.deep
    d.path('M176 155 C188 148 199 150 208 153 Q215 156 219 160 L215 163 '
           'Q195 153 176 158 Z',brow)
    d.path('M229 158 C237 151 245 149 251 152 L252 156 Q242 155 231 162 Z',brow)
    d.end(); d.end(); d.end()
    d.layer('nose-mouth')
    d.begin_clip(clip)
    # The nose bridge covers the inner corner of the far eye.
    d.path('M228 162 L232 162 C232 165 234.5 168 235 172 Q236 177 239 180 '
           'L231 183 C227 180 223.5 176 223 171 C223 167 226 164 228 162 Z',p.skin)
    # Bridge, tip and nostril are interior contours in a 45-degree turn.
    # The far cheek remains visible to their right. Avoid a full outlined
    # nose triangle: most of the volume comes from the two planes above.
    d.path('M229 164 Q226.5 171 230.5 179 Q232 182 235 185',
           stroke=p.deep if not p.void else '#353535',width=0.95,extra='opacity="0.65"')
    d.path('M229.5 191.5 Q234 191.2 237 192.7 Q241 192.3 243 189.5 '
           'Q242.8 194.5 238 195 Q233 194.5 229.5 191.5 Z',p.shade,extra='opacity="0.65"')
    d.path('M231 192 Q234 190.9 237 192.6 Q233.8 192.8 231.5 193 Z',
           p.deep if not p.void else '#444444')
    d.layer('mouth')
    # At rest the mouth wraps across the facial midline; the short far
    # half turns away and ends well inside the cheek silhouette.
    d.path('M212.5 211 Q220 211.5 225.5 210 Q229.5 209 231.5 210 Q235 209.3 240.5 209.5 '
           'Q236.5 214.5 228.5 215 Q220.5 215 212.5 211 Z',p.lip,extra='opacity="0.72"')
    d.path('M212.5 211 Q220 213.2 226.5 212.8 Q234 212.8 240.5 209.5',stroke=p.mouth,width=1.4)
    d.path('M221.5 214.7 Q229.5 215.9 236.5 213.4 Q233 217.2 226.5 217 Z',p.light,extra='opacity="0.55"')
    d.end()
    freckles(d,p,((180,187),(186,190),(192,185),(196,192),(203,187),(206,191),
                  (211,185),(216,189),(221,184),(225,187),(234,183),(239,181),(245,184),(249,182)))
    d.end(); d.end()


def cap_3q(d: Drawing, p: Palette, lock_visible: bool = True) -> None:
    ink = hair_ink(p)
    d.layer('hair-crown')
    shape(d,'M129 188 C111 174 107 148 113 124 C121 92 149 73 186 74 C226 73 257 99 264 131 Q270 153 259 176 Q260 146 244 134 C228 150 215 151 202 152 Q210 146 215 135 C191 154 173 158 158 157 Q149 170 158 193 Q147 190 144 179 C135 171 130 176 129 188 Z',p.hair,ink,2.8)
    d.path('M115 137 C118 105 141 85 172 80 Q141 94 136 129 L127 163 Q117 154 115 137 Z',p.hair_dark)
    d.path('M142 105 C158 83 193 77 221 90 C186 83 159 96 142 105 Z',p.hair_light)
    # Crown locks lead into the fringe, with internal tapered highlight shapes.
    strand(d,'M145 123 C162 90 200 83 229 99 C204 92 181 105 167 127 L158 157 Q138 155 145 123 Z',p,p.hair_mid)
    strand(d,'M212 96 C240 100 259 119 260 138 C254 132 248 131 244 134 Q226 151 202 152 C221 139 233 119 212 96 Z',p,p.hair)
    d.path('M237 108 Q254 124 255 137 Q247 122 234 119 Z',p.hair_light)
    d.end()
    d.layer('signature-lock')
    # A broad real lock passes under the wrap. Its root and tip are shared
    # between looks; the touched version is pigment, not a new shape.
    color=p.lock if lock_visible else p.hair
    shade=p.lock_shade if lock_visible else p.hair_mid
    strand(d,'M202 88 C219 107 215 123 200 138 C187 147 173 153 157 155 C175 143 177 134 179 121 C181 108 192 95 202 88 Z',p,color)
    d.path('M202 96 C207 118 192 135 172 146 C185 131 186 111 202 96 Z',shade)
    if not lock_visible and p.lock != p.hair:
        # At the opposite 45-degree turn only the edge of the original
        # anatomical lock is visible at the far temple. It is not recolored
        # on the near side by mirroring.
        strand(d,'M235 103 Q249 111 252 127 Q248 137 237 142 Q244 127 235 103 Z',p,p.lock)
        d.path('M243 113 Q249 125 242 136',stroke=p.lock_shade,width=1.4)
    d.end()
    d.layer('headband')
    # Forehead end is high, rear end descends behind the ear.
    shape(d,'M120 151 C132 118 157 96 189 88 C218 81 247 92 258 112 L261 125 C241 106 220 103 196 108 C168 114 145 131 132 161 Q124 159 120 151 Z',p.cloth,ink,2.45)
    d.path('M123 152 C137 124 161 106 190 99 C220 91 244 104 259 118 L261 125 C241 106 220 103 196 108 C168 114 145 131 132 161 Z',p.cloth_dark)
    d.path('M129 144 C149 111 180 94 210 94 Q237 96 251 110',stroke=p.cloth_light,width=2.3)
    stitch(d,'M128 148 C147 116 179 98 208 98 Q238 98 254 115',p)
    stitch(d,'M132 155 C151 125 178 110 201 105 Q236 101 257 120',p)
    d.end()


def draw_three_quarter(d: Drawing, p: Palette, *, lock_visible: bool = True) -> None:
    ponytail_3q(d,p); tie_3q(d,p); face_3q(d,p); cap_3q(d,p,lock_visible)


def svg_document(fragment: str, width: int = ART_WIDTH, height: int = SIZE, scale: int = 1) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width*scale}" '
            f'height="{height*scale}" viewBox="0 0 {width} {height}">\n{fragment}\n</svg>\n')


def ponytail_front(d: Drawing, p: Palette) -> None:
    if p.void:
        void_ponytail(d,p,'front')
        return
    d.layer('ponytail')
    strand(d,'M171 91 C140 103 114 99 94 115 C94 100 101 85 115 73 C91 79 78 88 69 91 C77 66 95 46 117 39 Q109 28 90 25 C120 13 147 21 166 36 C185 22 208 34 215 57 Q216 75 197 91 Z',p)
    strand(d,'M177 71 C156 37 128 30 104 44 C84 57 76 75 69 91 C93 74 114 61 135 61 C156 60 166 63 177 71 Z',p,p.hair_mid)
    d.path('M96 54 C121 27 151 43 164 56 C139 42 117 47 96 54 Z',p.hair_light)
    strand(d,'M181 82 C154 58 129 66 113 83 Q103 95 94 115 C120 100 134 101 151 90 Q168 83 181 82 Z',p,p.hair_dark)
    d.path('M111 96 Q143 67 168 80 Q145 80 111 96 Z',p.hair_mid)
    d.path('M167 37 Q183 52 184 72 M191 40 Q207 55 201 73',stroke=hair_ink(p),width=1.3)
    d.end()


def tie_front(d: Drawing, p: Palette) -> None:
    d.layer('headband-tails')
    ink=hair_ink(p)
    shape(d,'M137 151 Q134 180 119 210 L139 218 Q149 188 147 158 Z',p.cloth_dark,ink,2)
    shape(d,'M143 153 Q137 187 138 224 L156 226 Q157 192 152 160 Z',p.cloth,ink,2)
    d.path('M146 170 Q146 198 146 217',stroke=p.cloth_light,width=1.6)
    d.end()


def face_front(d: Drawing, p: Palette) -> None:
    d.layer('neck')
    shape(d,'M158 213 Q185 226 212 213 C207 242 207 264 220 284 L150 284 C169 264 166 239 158 213 Z',p.skin,p.ink,2.5)
    d.path('M159 216 Q185 228 211 216 L207 249 Q184 254 165 241 Z',p.shade)
    d.path('M173 254 Q177 269 171 279 M201 254 Q198 269 203 279',stroke=p.shade,width=1.3)
    d.end()
    d.layer('face')
    ear(d,p,'M137 173 C124 166 118 176 123 190 Q128 205 140 202 Z',
        'M132 178 Q123 176 128 187 Q133 198 137 194 Z','M128 182 Q135 180 135 190')
    ear(d,p,'M233 173 C246 166 252 176 247 190 Q242 205 230 202 Z',
        'M238 178 Q247 176 242 187 Q237 198 233 194 Z','M242 182 Q235 180 235 190')
    face=('M134 146 C134 113 156 96 185 96 C216 96 239 116 239 146 '
          'C241 165 238 185 232 202 C228 215 218 223 208 232 '
          'Q195 242 188 244 Q184.5 245 181 244 Q172 241 162 233 '
          'C150 224 140 215 135 201 '
          'C127 181 130 163 134 146 Z')
    shape(d,face,p.skin,p.ink,2.8)
    d.begin_clip(d.clip('face',face))
    d.path('M129 129 Q148 141 145 172 C141 193 150 212 166 225 Q179 235 195 240 L185 250 L128 239 Z',p.shade)
    d.path('M239 149 Q227 171 233 190 Q225 216 208 232 Q220 217 222 202 Q229 174 225 155 Z',p.shade,extra='opacity="0.55"')
    d.path('M149 193 Q165 185 176 192 Q168 200 153 200 Z',p.light,extra='opacity="0.35"')
    d.path('M194 191 Q206 186 221 194 Q216 201 201 199 Z',p.light,extra='opacity="0.35"')
    d.path('M182 174 Q180 183 178.5 190 Q178 195 184 197 L184 193 Q182 187 185 175 Z',p.shade,extra='opacity="0.30"')
    d.path('M186 188 Q189 189 189 191 Q187 193 183 192.7 Z',p.light,extra='opacity="0.65"')
    d.end(); d.end()
    d.layer('eyes')
    eye(d,p,'eye-left',160,171,'front')
    eye(d,p,'eye-right',209,171,'front',mirror=-1)
    d.layer('brows')
    b=p.hair_dark if not p.void else p.deep
    d.path('M141 158 C150 150 159 150.7 169 153 Q176 155 178 160 L174 164 '
           'C164 158 153 156.5 141 161 Z',b)
    d.path('M192 160 C203 151 212 150 220 152 Q226 154 230 158 L229 161 '
           'C218 156 205 157 197 163 L194 164 Z',b)
    d.end(); d.end()
    d.layer('nose-mouth')
    d.path('M182 182 Q179.5 187 179.5 190',stroke=p.shade,width=0.85,extra='opacity="0.43"')
    d.path('M178 194 Q182 193 185 195 Q188 195 192 193 Q189 198 185 198 Q181 197 178 194 Z',
           p.shade,extra='opacity="0.66"')
    d.path('M178.5 194.5 Q180 193.2 182 194 M188 194 Q190 192.9 191.5 194',
           stroke=p.deep if not p.void else '#484848',width=1.0)
    d.layer('mouth')
    d.path('M169.5 213 Q179 212.5 182 211.4 Q185 211 187 212 Q191 210.8 201.5 212.3 '
           'Q194 216.5 186 217 Q177 216.6 169.5 213 Z',p.lip,extra='opacity="0.72"')
    d.path('M169.5 213 Q179 214.2 184.5 214.1 Q191 214.6 201.5 212.3',stroke=p.mouth,width=1.4)
    d.path('M180 216 Q186 217.3 193 215.6 Q190 219.2 183 218.1 Z',p.light,extra='opacity="0.55"')
    d.end()
    freckles(d,p,((151,188),(156,187),(162,192),(167,188),(172,185),(175,190),(179,187),
                  (185,186),(190,188),(194,185),(198,189),(205,187),(209,192),(214,187),(219,190)))
    d.end()


def cap_front(d: Drawing, p: Palette) -> None:
    ink=hair_ink(p)
    d.layer('hair-crown')
    shape(d,'M127 189 C111 164 111 136 122 111 C133 87 159 75 185 75 C215 75 243 90 254 117 C265 143 255 168 241 190 Q246 168 233 148 Q222 156 209 158 L213 144 C196 158 178 158 165 157 Q153 159 141 164 L145 151 Q135 161 137 186 Q130 193 127 189 Z',p.hair,ink,2.8)
    d.path('M125 118 Q139 90 163 83 C143 100 133 121 135 154 L128 180 Q116 149 125 118 Z',p.hair_dark)
    strand(d,'M155 114 C171 84 200 79 222 93 C199 89 184 106 174 126 Q166 148 145 156 C152 143 150 135 155 114 Z',p,p.hair_mid)
    strand(d,'M211 88 C244 94 253 113 253 140 Q245 160 241 190 C239 167 228 158 231 140 C229 118 220 102 211 88 Z',p,p.hair_dark)
    strand(d,'M220 104 Q239 115 235 139 C224 154 210 159 196 159 Q211 146 212 129 Z',p,p.hair)
    d.path('M166 96 Q195 83 213 93 Q185 90 166 103 Z',p.hair_light)
    d.end()
    d.layer('signature-lock')
    strand(d,'M186 86 C204 102 200 124 185 141 C173 150 155 156 143 157 C162 145 164 133 165 119 C168 102 177 91 186 86 Z',p,p.lock)
    d.path('M184 94 Q191 117 174 139 Q167 145 153 151 C170 136 171 112 184 94 Z',p.lock_shade)
    d.end()
    d.layer('headband')
    shape(d,'M119 139 C131 113 155 98 184 95 C214 93 241 108 253 131 L255 144 C239 126 214 113 184 114 C156 114 134 130 124 150 Z',p.cloth,ink,2.4)
    d.path('M122 141 Q151 105 184 105 Q226 104 254 137 L255 144 C239 126 214 113 184 114 C156 114 134 130 124 150 Z',p.cloth_dark)
    d.path('M125 138 Q151 103 184 101 Q225 100 247 128',stroke=p.cloth_light,width=2.1)
    stitch(d,'M124 142 Q151 109 184 107 Q226 106 250 134',p)
    stitch(d,'M127 147 Q152 116 184 111 Q225 110 251 140',p)
    d.end()


def draw_front(d: Drawing,p: Palette) -> None:
    ponytail_front(d,p); tie_front(d,p); face_front(d,p); cap_front(d,p)


def ponytail_side(d: Drawing,p: Palette) -> None:
    if p.void:
        void_ponytail(d,p,'side')
        return
    d.layer('ponytail')
    strand(d,'M151 112 C121 132 98 163 69 164 C81 148 87 135 88 121 C63 137 38 141 19 132 C43 124 51 114 58 96 Q26 104 12 92 C40 87 47 68 64 51 C87 26 115 23 137 40 Q129 25 112 18 C140 14 161 32 169 54 Q194 79 171 105 Z',p)
    strand(d,'M155 79 C135 40 105 31 76 50 C51 65 41 88 12 92 C40 101 70 81 88 65 Q122 43 155 79 Z',p,p.hair_mid)
    d.path('M59 68 Q100 24 138 51 Q98 40 59 68 Z',p.hair_light)
    strand(d,'M158 91 C132 63 105 70 84 90 C65 110 52 126 19 132 C53 145 83 123 101 107 Q124 88 158 91 Z',p,p.hair)
    d.path('M59 121 Q113 73 141 87 Q115 85 59 121 Z',p.hair_mid)
    strand(d,'M163 100 C132 88 106 110 96 132 Q84 155 69 164 C104 159 120 135 135 120 Q148 107 163 100 Z',p,p.hair_dark)
    d.path('M92 147 Q117 112 146 104 Q117 130 92 147 Z',p.hair_mid)
    d.path('M137 40 Q156 61 157 81 M164 50 Q179 69 170 88',stroke=hair_ink(p),width=1.2)
    d.end()


def face_side(d: Drawing,p: Palette) -> None:
    d.layer('neck')
    shape(d,'M151 205 Q180 216 208 232 C205 254 210 271 220 284 L150 284 C162 262 165 243 151 205 Z',p.skin,p.ink,2.5)
    d.path('M153 207 Q179 218 208 231 L208 249 Q184 244 160 230 Z',p.deep)
    d.path('M176 250 Q179 269 173 281',stroke=p.shade,width=1.4)
    d.end()
    d.layer('face')
    # A genuine profile, not the three-quarter face with one eye removed.
    # The brow projects slightly, the nasal root sits behind it, and the
    # rounded tip, lips and chin all follow the same forward facial plane.
    face=('M132 140 C135 113 167 94 195 99 C228 99 249 121 251 143 '
          'C252 151 254 159 252 165 C250 169 249 173 251 177 '
          'C254 182 261.6 187.1 265.3 190.4 C267.8 192.7 267.7 194.6 264.5 196 '
          'C262 198 258 197 255 200 Q253 204 257 207 '
          'Q259 210 257 212 Q258 215 255 217 '
          'Q251 220 252 224 C253.5 232 249 238 242 240 '
          'C230 241 215 237 201 232 C179 226 160 216 150 206 '
          'Q137 188 133 168 Q130 153 132 140 Z')
    shape(d,face,p.skin,p.ink,2.8)
    clip=d.clip('face',face); d.begin_clip(clip)
    # The temple and jaw form a single soft-edged cel plane; leave the
    # cheekbone and the forward surface of the chin in the light.
    d.path('M132 133 Q156 140 170 164 C176 181 168 194 178 208 C190 220 215 234 242 239 L242 251 L130 240 Z',p.shade)
    d.path('M181 190 C193 183 207 181 219 185 Q230 189 236 192 C220 192 208 200 196 201 Q188 199 181 190 Z',p.light,extra='opacity="0.35"')
    # Side plane of the nose narrows at the root, widens over the ala and
    # joins the philtrum. The highlight follows the actual silhouette.
    d.path('M245 165 C246 175 248 181 251 186 C254 190 253 193 250 194 Q252 200 258 199 Q254 195 260 191 C253 185 251 178 250 173 Z',p.shade,extra='opacity="0.56"')
    d.path('M251 176 C255 183 261 187 265 191.1 Q265.7 193.1 262.8 192.8 C258 188 254 184 251 176 Z',p.light,extra='opacity="0.80"')
    d.path('M254 200 Q251 204 255 208 L252 210 Q249 204 252 201 Z',p.shade,extra='opacity="0.48"')
    d.path('M245 220 Q250 225 248 232 Q246 236 240 237 Q245 230 245 220 Z',p.light,extra='opacity="0.45"')
    d.end()
    ear(d,p,'M163 173 C154 164 142 171 143 186 C144 198 152 205 159 202 Q169 198 169 187 Z',
        'M158 177 C150 173 147 179 149 186 Q151 195 158 197 Q155 191 161 185 Z',
        'M151 181 Q158 178 162 185 Q156 188 157 192')
    d.end()
    d.layer('eyes')
    d.begin_clip(clip)
    eye(d,p,'eye',230,170,'side')
    d.layer('brows')
    d.path('M215 157 C224 152 237 152.5 245 156 Q247 158 247 160 L244 162 '
           'C235 157 225 156 216 160 Z',p.hair_dark if not p.void else p.deep)
    d.end(); d.end(); d.end()
    d.layer('nose-mouth')
    d.begin_clip(clip)
    d.path('M250 193.5 Q254 191.5 258 193.5 Q254 193.5 252.5 195 Z',p.deep if not p.void else '#444444')
    d.layer('mouth')
    d.path('M235 213 Q241 212 247 210.9 Q252 209.6 256.5 210.5 L257 212 '
           'Q253 215 246 215.5 Q239 215.5 235 213 Z',p.lip,extra='opacity="0.7"')
    d.path('M235 213 Q244 214.4 257 211.8',stroke=p.mouth,width=1.4)
    d.path('M241 215.3 Q248 216.5 253.5 214.7 Q249.7 218.1 245 217.2 Z',p.light,extra='opacity="0.55"')
    d.end()
    freckles(d,p,((208,187),(213,190),(219,188),(224,191),(229,186),(236,189),(242,187)))
    d.end(); d.end()


def cap_side(d: Drawing,p: Palette,lock_visible: bool) -> None:
    ink=hair_ink(p)
    d.layer('hair-crown')
    shape(d,'M133 201 C116 184 111 155 118 128 C124 97 153 75 188 75 C222 73 249 93 257 120 Q265 146 249 173 Q251 150 240 137 C226 152 211 155 200 155 Q209 143 213 132 Q187 151 173 154 Q164 165 166 190 Q155 189 152 178 C143 169 136 176 137 193 Z',p.hair,ink,2.8)
    d.path('M120 131 Q136 86 175 79 Q139 99 141 130 L135 183 Q115 160 120 131 Z',p.hair_dark)
    strand(d,'M141 128 C157 94 187 80 218 91 C189 87 166 113 164 137 L151 176 Q133 153 141 128 Z',p,p.hair_mid)
    strand(d,'M211 91 Q250 102 254 134 Q242 152 200 155 C223 136 228 115 211 91 Z',p)
    d.path('M231 106 Q246 117 251 134 Q243 123 230 118 Z',p.hair_light)
    d.end()
    d.layer('signature-lock')
    strand(d,'M198 86 C219 105 212 125 200 138 C185 151 171 156 158 158 Q175 145 178 126 C180 107 187 96 198 86 Z',p,p.lock if lock_visible else p.hair)
    d.path('M198 96 Q205 120 181 144 L168 152 Q183 132 185 115 Z',p.lock_shade if lock_visible else p.hair_mid)
    d.end()
    d.layer('headband')
    shape(d,'M124 151 C136 117 163 96 193 88 C222 81 243 92 253 111 L256 124 C237 107 218 104 198 108 Q153 118 135 161 Z',p.cloth,ink,2.45)
    d.path('M126 154 Q153 110 194 100 Q232 92 254 118 L256 124 C237 107 218 104 198 108 Q153 118 135 161 Z',p.cloth_dark)
    d.path('M132 144 Q155 108 193 94 Q226 91 247 109',stroke=p.cloth_light,width=2.2)
    stitch(d,'M130 149 Q156 111 193 98 Q226 94 250 114',p)
    stitch(d,'M135 155 Q158 119 198 105 Q231 99 254 120',p)
    d.end()


def draw_side(d: Drawing,p: Palette, *, lock_visible: bool=True) -> None:
    ponytail_side(d,p); tie_3q(d,p); face_side(d,p); cap_side(d,p,lock_visible)


def rear_neck(d: Drawing,p: Palette,three_quarter: bool) -> None:
    d.layer('neck')
    if three_quarter:
        shape(d,'M157 209 Q187 225 216 210 Q210 245 214 263 L220 284 L150 284 Q169 263 157 209 Z',p.skin,p.ink,2.5)
        d.path('M157 215 Q185 230 216 215 Q209 239 214 252 Q187 249 165 239 Z',p.shade)
    else:
        shape(d,'M158 209 Q185 224 212 209 Q205 257 220 284 L150 284 Q175 257 158 209 Z',p.skin,p.ink,2.5)
        d.path('M160 212 Q185 224 211 212 L207 242 Q185 253 165 242 Z',p.shade)
    d.end()


def rear_tie(d: Drawing,p: Palette,three_quarter: bool) -> None:
    d.layer('headband-tails')
    ink=hair_ink(p)
    if three_quarter:
        # The knot moves with the anatomical rear, not the center of the image.
        d.group('translate(-27 -3)')
    shape(d,'M180 159 Q176 183 162 215 L184 225 Q195 193 190 169 Z',p.cloth_dark,ink,2)
    shape(d,'M189 161 Q198 182 207 217 L186 226 Q181 194 182 169 Z',p.cloth,ink,2)
    d.path('M185 178 Q180 203 175 214 M192 177 Q197 199 199 215',stroke=p.cloth_light,width=1.5)
    shape(d,'M175 155 Q185 149 195 156 L195 168 Q184 175 175 165 Z',p.cloth,ink,2)
    d.path('M181 155 Q185 161 181 168 M190 155 Q187 161 191 168',stroke=p.cloth_dark,width=1.6)
    if three_quarter: d.end()
    d.end()


def draw_back(d: Drawing,p: Palette, *, three_quarter: bool=False) -> None:
    ink=hair_ink(p)
    rear_neck(d,p,three_quarter)
    d.layer('face')
    if three_quarter:
        shape(d,'M128 137 Q134 99 184 97 C230 97 251 119 247 165 Q250 193 230 217 Q210 239 182 238 Q156 232 141 211 Q122 184 128 137 Z',p.skin,p.ink,2.6)
        ear(d,p,'M230 173 C243 165 252 175 247 190 Q242 204 233 202 L226 190 Z','M238 178 Q248 178 242 189 L236 195 Q239 186 233 185 Z','M241 182 Q235 182 235 190')
    else:
        shape(d,'M132 141 Q134 101 185 96 Q236 101 238 141 Q246 194 225 218 Q207 238 185 240 Q163 238 145 218 Q124 194 132 141 Z',p.skin,p.ink,2.6)
        ear(d,p,'M138 175 Q123 167 123 184 Q125 202 140 203 Z','M131 177 Q126 181 132 194 L137 195 Z','M129 181 Q136 181 135 191')
        ear(d,p,'M232 175 Q247 167 247 184 Q245 202 230 203 Z','M239 177 Q244 181 238 194 L233 195 Z','M241 181 Q234 181 235 191')
    d.end()
    d.layer('hair-crown')
    if three_quarter:
        shape(d,'M126 183 C111 153 119 112 140 92 C162 69 201 69 225 88 C251 109 260 145 245 174 Q237 167 230 176 Q226 194 213 203 L213 192 Q195 215 180 218 L184 205 Q163 218 147 216 Q149 202 137 195 Z',p.hair,ink,2.7)
        strand(d,'M162 83 C132 103 122 134 137 165 Q153 187 147 216 Q171 201 169 174 Q144 130 162 83 Z',p,p.hair_dark)
        strand(d,'M186 78 C155 109 156 139 172 163 Q192 184 180 218 C205 207 214 180 195 153 Q174 123 186 78 Z',p,p.hair_mid)
        strand(d,'M207 84 C202 119 207 150 229 168 Q229 187 213 203 Q235 194 241 174 Q258 130 207 84 Z',p)
    else:
        shape(d,'M129 183 C107 148 117 108 142 89 Q185 60 228 89 C253 108 263 148 241 183 Q232 183 229 198 L212 214 L214 204 Q201 219 185 220 Q170 221 156 204 L158 214 L141 198 Q136 183 129 183 Z',p.hair,ink,2.7)
        strand(d,'M164 84 Q125 115 138 157 Q153 191 158 214 Q175 192 160 158 Q146 115 164 84 Z',p,p.hair_dark)
        strand(d,'M186 76 Q164 113 179 153 Q194 187 185 220 Q207 198 201 158 Q184 119 186 76 Z',p,p.hair_mid)
        strand(d,'M207 83 Q241 109 236 148 Q222 188 212 214 Q204 191 216 158 Q233 116 207 83 Z',p)
    d.end()
    d.layer('headband')
    if three_quarter:
        shape(d,'M121 133 Q151 154 181 151 Q218 148 249 119 L252 132 Q225 161 184 169 Q150 175 125 149 Z',p.cloth,ink,2.4)
        d.path('M123 140 Q151 166 184 159 Q224 155 250 126 L252 132 Q225 161 184 169 Q150 175 125 149 Z',p.cloth_dark)
        stitch(d,'M124 138 Q152 159 184 155 Q222 151 249 124',p)
        stitch(d,'M128 146 Q154 170 185 164 Q225 159 250 130',p)
    else:
        shape(d,'M121 129 Q152 151 185 153 Q218 151 249 129 L248 145 Q217 170 185 172 Q153 170 122 145 Z',p.cloth,ink,2.4)
        d.path('M122 139 Q155 161 185 163 Q217 161 248 139 L248 145 Q217 170 185 172 Q153 170 122 145 Z',p.cloth_dark)
        stitch(d,'M123 134 Q154 156 185 158 Q216 156 247 134',p)
        stitch(d,'M124 142 Q154 165 185 167 Q216 165 246 142',p)
    d.end()
    rear_tie(d,p,three_quarter)
    # Ponytail is in front of the crown when viewed from behind, and ends
    # above the lower tie. It is an independently paintable piece.
    if p.void:
        void_ponytail(d,p,'back_3q' if three_quarter else 'back')
        return
    d.layer('ponytail')
    if three_quarter:
        strand(d,'M182 85 C163 69 138 56 119 66 Q91 83 70 78 Q82 66 88 52 Q69 54 60 43 Q93 42 112 24 Q145 10 166 38 C169 24 166 16 158 10 Q198 14 200 54 C214 69 203 91 190 108 Q183 129 168 142 Q173 123 168 111 Q152 123 129 124 Q151 108 151 94 Q136 103 119 99 Q138 91 145 78 Z',p)
        strand(d,'M184 83 C164 43 127 28 104 43 Q85 57 60 43 C87 68 113 49 134 55 Q165 64 184 83 Z',p,p.hair_mid)
        strand(d,'M187 91 C160 61 136 74 119 99 Q148 102 164 89 Q178 88 187 91 Z',p,p.hair_dark)
        strand(d,'M194 76 Q200 101 168 142 C180 116 165 106 178 90 Z',p,p.hair_mid)
        d.path('M113 39 Q149 25 170 57 Q140 37 113 39 Z',p.hair_light)
    else:
        strand(d,'M185 86 C167 62 141 60 121 78 Q104 92 91 90 Q107 70 109 55 Q86 59 75 50 Q102 43 120 26 C144 11 164 24 177 40 Q183 22 178 11 C212 19 225 41 222 61 Q236 86 217 110 Q210 128 194 140 Q195 122 185 112 Q173 134 151 139 Q160 117 152 104 Q138 116 120 110 Q140 97 145 83 Z',p)
        strand(d,'M182 84 C167 42 137 32 120 48 Q100 67 75 50 C98 76 125 59 144 63 Q166 68 182 84 Z',p,p.hair_mid)
        strand(d,'M185 84 Q177 42 178 11 Q218 23 222 61 Q224 98 194 140 Q197 113 185 84 Z',p,p.hair)
        strand(d,'M185 84 Q152 63 120 110 Q145 116 162 99 Q165 122 151 139 Q180 127 185 112 Q194 94 185 84 Z',p,p.hair_dark)
        d.path('M187 30 Q213 50 210 78 Q207 51 187 30 Z',p.hair_light)
    d.end()


VIEWS = ('front','front_3q','side','back_3q','back','back_3q_left','side_left','front_3q_left')
LABELS = ('Front','Three-quarter R','Right','Rear three-quarter R','Back','Rear three-quarter L','Left','Three-quarter L')


def draw_head(look: str='normal', view: str='front_3q', *, prefix: str='fia', mirrored_figure: bool=False) -> str:
    """Return a standalone SVG fragment. Left directions mirror symmetric
    contours, but the signature lock is kept on one anatomical side.
    """
    if view not in VIEWS:
        raise ValueError(f'Unknown view: {view}')
    p=LOOKS[look]
    d=Drawing(prefix)
    opposite=view.endswith('_left') or mirrored_figure
    base=view.removesuffix('_left')
    if opposite and not mirrored_figure:
        d.group('translate(370 0) scale(-1 1)')
    if base=='front':
        draw_front(d,p)
    elif base=='front_3q':
        draw_three_quarter(d,p,lock_visible=not opposite)
    elif base=='side':
        draw_side(d,p,lock_visible=not opposite)
    else:
        draw_back(d,p,three_quarter=base=='back_3q')
    if opposite and not mirrored_figure: d.end()
    return (f'<g data-neck-x="{NECK[0]}" data-neck-y="{NECK[1]}">'
            + d.fragment() + '</g>')


def sheet(views: tuple[str, ...] = VIEWS, columns: int = 4) -> str:
    """Review plates with uniform scale and no art outside its panel."""
    from math import ceil
    cell_w, cell_h = 330, 294
    scale = 0.82
    rows_per_look = ceil(len(views) / columns)
    width = columns * cell_w + 40
    height = 78 + len(LOOKS) * rows_per_look * (cell_h+28) + 20
    out=[f'<rect width="{width}" height="{height}" fill="#e1e3e6"/>',
         '<text x="22" y="34" font-family="sans-serif" font-size="26" font-weight="700" fill="#302d31">FIA / independent head study</text>',
         '<text x="22" y="58" font-family="sans-serif" font-size="14" fill="#55525b">Hand-authored SVG curves · normal / touched / void · no chargen</text>']
    for r,look in enumerate(LOOKS):
        for i,view in enumerate(views):
            col=i%columns; row=r*rows_per_look+i//columns
            x=20+col*cell_w; y=78+row*(cell_h+28)
            out.append(f'<rect x="{x+2}" y="{y}" width="{cell_w-8}" height="{cell_h-5}" rx="7" fill="#d4d7db"/>')
            out.append(f'<g transform="translate({x+8} {y+12}) scale({scale})">{draw_head(look,view,prefix=f"{look}-{i}")}</g>')
            label=LABELS[VIEWS.index(view)]
            out.append(f'<text x="{x+8}" y="{y+cell_h+13}" font-family="sans-serif" font-size="13" font-weight="600" fill="#302d31">{look.title()} · {escape(label)}</text>')
    return svg_document('\n'.join(out),width,height)


def portrait_sheet() -> str:
    """Large, uncluttered comparison of the three looks in the hero view."""
    w,h=1200,520
    out=[f'<rect width="{w}" height="{h}" fill="#d4d7db"/>',
         '<text x="24" y="35" font-size="24" font-family="sans-serif" font-weight="700" fill="#302d31">FIA / facial artwork study</text>',
         '<text x="24" y="57" font-size="14" font-family="sans-serif" fill="#55525b">Same authored contours, three appearances</text>']
    for i,look in enumerate(LOOKS):
        x=24+i*395
        out.append(f'<g transform="translate({x} 75) scale(1.36)">{draw_head(look,"front_3q",prefix=f"portrait-{look}")}</g>')
        out.append(f'<text x="{x+190}" y="497" font-family="sans-serif" font-size="16" font-weight="600" fill="#302d31" text-anchor="middle">{look.title()}</text>')
    return svg_document('\n'.join(out),w,h)


def write_outputs(outdir: Path, write_png: bool=False) -> tuple[Path,Path|None]:
    outdir.mkdir(parents=True,exist_ok=True)
    path=outdir/'fia_head_from_scratch.svg'
    path.write_text(sheet(),encoding='utf-8')
    principal=outdir/'principal_views.svg'
    principal.write_text(sheet(VIEWS[:5],columns=5),encoding='utf-8')
    portrait=outdir/'portraits.svg'
    portrait.write_text(portrait_sheet(),encoding='utf-8')
    # Individual art is intentionally transparent, with a common neck pivot.
    for look in LOOKS:
        for view in VIEWS:
            # Expanded viewBox so the opposite-facing ponytail is never clipped.
            fragment=draw_head(look,view,prefix=f'{look}-{view}')
            (outdir/f'{look}-{view}.svg').write_text(svg_document(fragment,ART_WIDTH,SIZE),encoding='utf-8')
    png=None
    if write_png:
        import cairosvg
        png=path.with_suffix('.png')
        for svg in (path, principal, portrait):
            cairosvg.svg2png(url=str(svg),write_to=str(svg.with_suffix('.png')))
    return path,png


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--outdir',type=Path,default=Path('build/fia_head_study'))
    parser.add_argument('--png',action='store_true',help='Also rasterize the sheet (optional CairoSVG)')
    args=parser.parse_args()
    for path in write_outputs(args.outdir,args.png):
        if path: print(path)


if __name__=='__main__':
    main()
