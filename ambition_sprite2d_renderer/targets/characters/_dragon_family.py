"""Paint articulated anatomy shared by Hydra and Wyvern."""

from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path

from ...authoring.common_draw import cartoon
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.part_scene import reflect
from ...authoring.rig import add, direction_degrees, lerp, rotate_point, smooth_track
from ...authoring.sheet_build import build_sheet
from ...authoring.skeleton import two_bone_ik_points
from ...core.curves import catmull_rom_path
from ...core.measure import body_metrics_for_box
from ._rat_parts import limb_segment

STANCE = .68
LOOPS = {'idle', 'walk', 'run', 'fall', 'fly', 'fly_idle', 'death_idle'}
TAIL_LENGTHS = (33., 32., 29., 27., 25., 22., 19.)
TAIL_RADII = (22., 19., 15., 12., 9., 7., 4.5, 2.8)
NECK_LENGTHS = (33., 35., 30.)
NECK_RADII = (23., 19., 15., 11.)

GROUND_ROWS = (
    ('idle', 12, 105), ('walk', 16, 90), ('run', 16, 65),
    ('notice', 8, 80), ('windup', 12, 75), ('attack_side', 16, 70),
    ('jump', 10, 80), ('fall', 8, 85), ('hit', 8, 70),
    ('death', 14, 85), ('death_idle', 1, 200), ('turnaround', 5, 100),
)
FLIGHT_ROWS = (
    ('takeoff', 16, 70), ('fly_idle', 12, 100), ('fly', 16, 70), ('dive', 12, 68),
)


@dataclass(frozen=True)
class DragonPalette:
    ink: str
    skin: str
    light: str
    shade: str
    far: str
    far_light: str
    belly: str
    belly_dark: str
    horn: str
    horn_dark: str
    eye: str


@dataclass(frozen=True)
class WingedDragonPalette(DragonPalette):
    membrane: str
    membrane_light: str
    membrane_dark: str


@dataclass(frozen=True)
class DragonPose:
    bob: float = 0.
    pitch: float = 0.
    head: float = 0.
    jaw: float = 0.
    dead: float = 0.
    recoil: float = 0.
    attack: float = 0.


def shape(c, points, color, edge=None, width=1.6):
    c.poly(catmull_rom_path(points, steps=7), color, edge, width)


def line(c, points, color, width=1.2):
    c.line(catmull_rom_path(points, closed=False, steps=7), color, width)


def reflect_local_y(c):
    """Reflect local paint about the part pivot, without moving its rig.

    Positive local X runs from a joint toward the next joint. A tail's
    outward-pointing axis is opposite the headward neck axis; similarly,
    a mirrored wing needs the opposite transverse paint direction.
    """
    if not c.cached:
        assert c.local.transform is None
        y0 = c.center[1]
        c.local.transform = lambda pt: (pt[0], 2*y0-pt[1])


def chain(origin, lengths, directions):
    """Use a fixed length and an absolute angle for each link."""
    points = [origin]
    for length, direction in zip(lengths, directions, strict=True):
        points.append(add(points[-1], rotate_point((length, 0.), direction)))
    return points


class DragonArt:
    """Supply paint and publish the anatomy that each variant poses."""

    def __init__(self, palette, *, flight=False, ground_rows=GROUND_ROWS):
        self.p = palette
        self.CONTOUR = cartoon(palette.ink)
        self.base_rows = ground_rows + FLIGHT_ROWS if flight else ground_rows
        self.mirror_of = {name + '~mirrored': name for name, _, _ in self.base_rows if name != 'turnaround'}
        self.ROWS = self.base_rows + tuple(
            (name + '~mirrored', count, ms) for name, count, ms in self.base_rows if name != 'turnaround'
        )
        self.TWEENS = [
            name for name, _, _ in self.ROWS
            if self.mirror_of.get(name, name) not in ('turnaround', 'death_idle')
        ]
        bindings = {
            'default': 'idle', 'locomotion.walk': 'walk', 'locomotion.run': 'run',
            'locomotion.turnaround': 'turnaround', 'locomotion.jump': 'jump',
            'locomotion.fall': 'fall', 'action.melee.primary': 'attack_side',
            'combat.hurt': 'hit', 'combat.death': 'death',
        }
        if flight:
            bindings['locomotion.fly'] = 'fly'
        self.ACTOR_METADATA = {
            'actor': {'character_id': self.TARGET_NAME, 'display_name': self.DISPLAY_NAME},
            'body': {
                'body_plan': 'BeastBiped' if flight else 'Quadruped',
                'body_kind': 'Standard', 'mass_class': 'Heavy', 'locomotion_hint': 'Walk',
            },
            'capabilities': {'traversal': {'walk': True, 'jump': True, 'fly': flight}},
            'brain': {'default_preset': 'patrol_peaceful'},
            'actions': {'default_preset': 'peaceful'},
            'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 0}},
            'animation_bindings': {
                role: {'animation': row, 'events': []} for role, row in bindings.items()
            },
        }

    @staticmethod
    def state(row, t):
        wave = math.tau * t
        if row == 'idle':
            return DragonPose(bob=math.sin(wave), head=3. * math.sin(wave), jaw=-4.)
        if row in ('walk', 'run'):
            speed = 1. if row == 'walk' else 1.5
            return DragonPose(bob=-2. * speed * math.sin(wave) ** 2, pitch=2. * math.sin(wave))
        if row == 'notice':
            rise = math.sin(math.pi * t)
            return DragonPose(bob=-4. * rise, pitch=-4. * rise, head=-14. * rise, jaw=9. * rise)
        if row == 'windup':
            load = smooth_track(t, [(0., 0.), (.7, 1.), (1., .75)])
            return DragonPose(bob=7. * load, pitch=-7. * load, head=-22. * load, jaw=22. * load)
        if row == 'attack_side':
            strike = smooth_track(t, [(0., 0.), (.42, 1.), (.63, .8), (1., 0.)])
            return DragonPose(bob=2. * strike, pitch=4. * strike, head=18. * strike,
                              jaw=29. * strike, attack=strike)
        if row == 'hit':
            recoil = math.sin(math.pi * t)
            return DragonPose(bob=5. * recoil, pitch=-8. * recoil,
                              head=-17. * recoil, jaw=12. * recoil, recoil=recoil)
        if row in ('death', 'death_idle'):
            dead = 1. if row == 'death_idle' else smooth_track(t, [(0., 0.), (.8, 1.), (1., 1.)])
            return DragonPose(bob=34. * dead, pitch=5. * dead, jaw=9. * dead, dead=dead)
        if row in ('jump', 'fall', 'takeoff', 'fly', 'fly_idle', 'dive'):
            rise = smooth_track(t, [(0., 0.), (.28, 0.), (1., 1.)]) if row == 'takeoff' else 1.
            pitch = 16. if row == 'dive' else -8.
            return DragonPose(bob=rise * (-33. + 5. * math.sin(wave)), pitch=rise * pitch)
        raise ValueError(row)

    def scales(self, c, points, radius, shadow=None, light=None):
        p = self.p
        shadow = p.shade if shadow is None else shadow
        light = p.light if light is None else light
        for x, y in points:
            line(c, [(x - radius, y), (x, y + radius * .52), (x + radius, y)], shadow, .85)
            c.line([(x - radius * .42, y - 1.2), (x + radius * .36, y - 1.2)], light, .65)

    def spine(self, c, x, y, height, width):
        p = self.p
        shape(c, [(x - width, y + 4), (x - 3, y - height), (x + 3, y - height * .74),
                  (x + width, y + 3)], p.horn_dark, p.ink, 1.15)
        line(c, [(x - width + 2, y), (x - 3, y - height * .75), (x + 2, y - 4)], p.horn, .9)

    def eye(self, c, at, tilt, blink, *, small=False):
        p = self.p
        x, y = at
        width = 5.1 if small else 7.2
        if blink:
            c.line([(x - width, y + 1), (x + width, y - 1)], p.ink, 1.3)
            return
        c.oval(at, width, width * .59, p.eye, p.ink, 1.25, tilt)
        c.oval((x + width * .14, y), width * .2, width * .48, p.ink, None, angle=tilt)
        c.disk((x - width * .26, y - .8), width * .13, p.horn, None)

    def axial(self, c, name, a, b, first, last, parent, tail=False):
        p = self.p
        length = round(math.dist(a, b), 4)
        overlap = min(first * .48, 9.)
        with c.part(name, at=a, degrees=direction_degrees(a, b), parent=parent,
                    key=('axial', length, first, last, tail)):
            if tail:
                reflect_local_y(c)
            if tail:
                self.spine(c, length * .43, -lerp(first, last, .43), first * .64, first * .36)
            shape(c, [(-overlap, -first * .58), (0, -first),
                      (length * .47, -lerp(first, last, .47)), (length, -last),
                      (length + overlap, -last * .58), (length + overlap, last * .58),
                      (length, last), (length * .48, lerp(first, last, .48)),
                      (0, first), (-overlap, first * .6)], p.skin, p.ink, 1.6)
            shape(c, [(-overlap * .6, first * .18), (0, first * .26),
                      (length * .53, lerp(first, last, .53) * .32), (length + overlap * .68, last * .28),
                      (length, last * .94), (length * .53, lerp(first, last, .53) * .94),
                      (0, first * .94), (-overlap * .6, first * .58)], p.belly)
            for t in (.18, .54, .85):
                x = length * t
                radius = lerp(first, last, t)
                line(c, [(x + 2, radius * .35), (x + .2, radius * .67), (x - 1, radius * .89)],
                     p.belly_dark, .85)
            self.scales(c, [(length * t, -lerp(first, last, t) * .36) for t in (.2, .57, .84)],
                        min(4.2, first * .36))

    def leg(self, c, name, hip, foot, fore, near, view, pitch):
        p = self.p
        col, light = (p.skin, p.light) if near or view == 'front' else (p.far, p.far_light)
        offset = rotate_point((0. if view == 'front' else 6., 11.), pitch)
        goal = (foot[0] - offset[0], foot[1] - offset[1])
        bend = (-1. if fore else 1.) if view != 'front' else (-1. if near else 1.)
        if view == 'front':
            # Fore-aft bend projects into depth in this view.
            upper, lower = (30., 26.) if fore else (23., 21.)
        else:
            upper, lower = (53., 49.) if fore else (55., 50.)
        knee, ankle = two_bone_ik_points(hip, goal, upper, lower, bend=bend, extension_margin=.8)
        toe = add(ankle, offset)
        width = 16. if fore else 22.
        width *= 1. if near or view == 'front' else .84
        with c.part(name + '_paw', at=toe, degrees=pitch, parent=name + '_wrist',
                    key=('paw', view, col)):
            if view == 'front':
                points = [(-11, -5), (-9, -10), (9, -10), (11, -5), (14, 4), (0, 7), (-14, 4)]
                toes = (-8, 0, 8)
            else:
                points = [(-10, -5), (-7, -10), (4, -8), (12, -5), (17, 1), (13, 7), (-8, 6)]
                toes = (3, 8, 13)
            shape(c, points, col, p.ink, 1.55)
            for x in toes:
                shape(c, [(x - 2, 3), (x + 3, 3), (x + 4, 6), (x + 1, 10)], p.horn, p.ink, .8)
                c.line([(x - 1, 1), (x + 2, 2)], light, 1.)
        for label, a, b, first, last, parent in (
            ('wrist', ankle, toe, 7., 6., name + '_lower'),
            ('lower', knee, ankle, width * .65, 7., name + '_upper'),
            ('upper', hip, knee, width, width * .68, 'torso'),
        ):
            limb_segment(c, f'{name}_{label}', a, b, first, last, col, light, p.ink, parent=parent)

    def torso(self, c, root, pitch, view):
        p = self.p
        front = view == 'front'
        back = -55 if front else -87 if view == 'quarter' else -100
        breast = 55 if front else 84
        with c.part('torso', at=root, degrees=pitch, key=('torso', view)):
            for x in range(back + 14, breast - 8, 23):
                self.spine(c, x, -37, 16, 11)
            shape(c, [(back, -13), (back + 16, -34), (back * .48, -46), (0, -50),
                      (breast * .73, -43), (breast, -22), (breast + 4, 7), (breast - 7, 28),
                      (breast * .38, 42), (back * .24, 41), (back + 18, 32), (back, 13)],
                  p.skin, p.ink, 2.25)
            shape(c, [(back + 8, -21), (back * .49, -38), (0, -44), (breast * .59, -37),
                      (breast - 9, -25), (breast * .47, -12), (0, -12), (back * .68, -7)], p.light)
            shape(c, [(back + 12, 15), (back * .62, 17), (0, 24), (breast * .69, 14),
                      (breast - 4, 5), (breast - 10, 27), (breast * .38, 36),
                      (back * .22, 35), (back + 16, 27)], p.belly)
            for x in range(back + 24, breast - 9, 17):
                line(c, [(x + 1, 20), (x + 4, 26), (x + 1, 32)], p.belly_dark, 1.2)
            self.scales(c, [(x + shift, y) for y, shift in ((-16, 0), (-4, 7), (7, 0))
                            for x in range(back + 21, breast - 16, 16)], 3.6)

    def head(self, c, at, degrees, view, jaw, blink, parent):
        p = self.p
        front = view == 'front'
        reach = 31. if view == 'quarter' else 44.
        jaw_at = add(at, rotate_point((0., 9.) if front else (-5., 9.), degrees))
        with c.part('head_jaw', at=jaw_at, degrees=degrees + jaw * (.25 if front else 1.),
                    parent='head', key=('jaw', view)):
            points = [(-22, -6), (-16, 13), (0, 20), (16, 13), (22, -6)] if front else [
                (-18, -6), (1, -7), (reach - 4, -4), (reach, 1), (reach - 7, 9), (2, 16), (-17, 9),
            ]
            shape(c, points, p.belly, p.ink, 1.5)
            for x in (-13, 11) if front else (11, 26):
                c.poly([(x - 3, 2), (x + 3, 2), (x + 1, -5)], p.horn, p.ink, .8)
        with c.part('head', at=at, degrees=degrees, parent=parent, key=('head', view, blink)):
            if front:
                for side in (-1, 1):
                    shape(c, [(side * 13, -16), (side * 24, -29), (side * 26, -45),
                              (side * 32, -33), (side * 30, -14)], p.horn, p.ink, 1.5)
                shape(c, [(-25, -17), (-18, -29), (0, -25), (18, -29), (25, -17),
                          (28, -2), (22, 11), (0, 16), (-22, 11), (-28, -2)], p.skin, p.ink, 1.85)
                for side in (-1, 1):
                    self.eye(c, (side * 13, -11), side * 15, blink)
                    c.oval((side * 8, 4), 3., 1.7, p.ink, None)
                line(c, [(-18, 10), (0, 9), (18, 10)], p.shade, 1.25)
            else:
                shape(c, [(-18, -16), (-33, -28), (-35, -46), (-26, -38), (-13, -26), (-7, -16)],
                      p.horn, p.ink, 1.5)
                shape(c, [(-23, -9), (-19, -23), (-6, -28), (17, -19), (reach - 7, -17),
                          (reach + 1, -11), (reach + 5, -4), (reach, 6), (13, 9), (0, 15), (-20, 11)],
                      p.skin, p.ink, 1.85)
                shape(c, [(-16, -20), (-5, -23), (13, -16), (reach - 8, -14),
                          (reach - 2, -9), (12, -10), (-8, -13)], p.light)
                self.eye(c, (1, -10), 12., blink)
                if view == 'quarter':
                    self.eye(c, (17, -12), 18., blink, small=True)
                c.oval((reach - 6, -6), 3.1, 1.75, p.ink, None)
                line(c, [(-6, 6), (reach * .5, 5), (reach - 4, 4)], p.shade, 1.2)

    def render_frame(self, row, index, count):
        if row == 'turnaround':
            view = 'front' if index == 2 else 'quarter' if index in (1, 3) else 'side'
            frame = self.scene('idle', 0, 12, view).finish()
            return reflect(self, frame) if index < 2 else frame
        mirrored = row in self.mirror_of
        source = self.mirror_of.get(row, row)
        frame = self.scene(source, index, count).finish()
        return reflect(self, frame) if mirrored else frame

    def render(self, out_dir, *, attack_hitboxes=None, **opts):
        del opts
        out_dir = Path(out_dir)
        transform = {}
        files = build_sheet(
            target=self.TARGET_NAME, rows=self.ROWS, render_fn=self.render_frame, out_dir=out_dir,
            frame_size=self.FRAME_SIZE, auto_crop=False, actor_metadata=self.ACTOR_METADATA,
            body_metrics_fn=lambda w, h: body_metrics_for_box(self.BODY_BOX, w, h),
            animation_key_map={row: row for row, _, _ in self.base_rows}, mirror_of=self.mirror_of,
            attack_hitboxes=attack_hitboxes,
            pose_bodies='authored', parts=True, frame_transform_out=transform, tween_rows=self.TWEENS,
        )
        parts = publish_rig_flipbook(
            self.TARGET_NAME, self.ROWS, self.render_frame, files, transform, out_dir,
            tween_rows=self.TWEENS, require_parts=True,
        )
        keys = ('spritesheet', 'yaml', 'ron', 'actor', 'preview', 'canonical', 'canonical_transparent')
        return [files[key] for key in keys if files.get(key)] + list(parts.values())
