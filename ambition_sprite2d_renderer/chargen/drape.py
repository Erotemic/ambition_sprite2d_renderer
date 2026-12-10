"""Waist-suspended coat panels and their cheap, pose-driven articulation.

A closed long coat is two broad, overlapping front/rear shells, NOT a tube
around each leg. Both hang from one waist pivot. The authored rest shell
provides clearance; the motion pass follows the envelope of the solved legs
and gathers the cloth when both legs compress. No cloth simulation, special
runtime renderer, or additional limb IK is required.
"""
from __future__ import annotations

import math
from dataclasses import replace

from .geometry import wrap180, smoothstep
from .garment import GarmentLoft

PANEL_BONES = ("outer_drape_front", "outer_drape_back")
SKIRT_PANEL_BONES = ("bottom_drape_front", "bottom_drape_back")
PANEL_PAIRS = (PANEL_BONES, SKIRT_PANEL_BONES)


def hanging_enabled(outfit) -> bool:
    return (outfit.outer_drape == "hanging" and outfit.outer in ("coat", "robe")
            and outfit.outer_length != "hip" and not outfit.outer_open
            and outfit.outer_vent == 0.)


def panel_margin(front: bool):
    """Wide overlapping panels: no seam down the middle of either axial view.

    The overlap around both flanks leaves room for the panels to swing apart
    without opening a hole immediately below their common waist attachment.
    """
    centre = 0. if front else 180.
    return lambda a, y: (147. - abs(wrap180(a-centre))) * .20


def hanging_loft(fig, loft):
    """Let a continuous skirt release toward the hem in both dimensions.

    Extend the existing fitted skirt profile rather than construct a second
    waist. The additional clearance goes to the lower cloth, not the body.
    """
    def section(y):
        r = loft.section(y)
        t = smoothstep(fig.y_belt, loft.bottom, y)
        return replace(r, rx=r.rx + 2.2*fig.k*t,
                       rzf=r.rzf + 7.0*fig.k*t,
                       rzb=r.rzb + 7.0*fig.k*t)
    return GarmentLoft([r.y for r in loft.keys], section)


def _local(point, origin, rotation):
    x, y = point[0]-origin[0], point[1]-origin[1]
    r = math.radians(-rotation)
    c, s = math.cos(r), math.sin(r)
    return c*x-s*y, s*x+c*y


def cloth_channels(world, rest, view, *, px_per_cm: float, panel_bones=PANEL_BONES) -> dict[str, float]:
    """Return secondary-motion channels using the final 2D IK solution.

    The same named panel bones are used for either view/handedness. Front
    and rear respond to the forwardmost and rearwardmost legs respectively;
    axial views use their common lateral movement. No state or frame-order
    dependence. Scales are local to the cloth raster, not the skeleton.
    """
    if not all(b in world and b in rest for b in panel_bones):
        return {}
    pivot = panel_bones[0]
    spin = world['pelvis'].angle-rest['pelvis'].angle
    samples = []
    for side in ('near', 'far'):
        # Sample most of the hanging cloth's span, not the foot/toe angle.
        def point(pose):
            a = pose[f'{side}_leg_l'].origin
            b = pose[f'{side}_leg_foot'].origin
            return (a[0]*.30+b[0]*.70, a[1]*.30+b[1]*.70)
        x, y = _local(point(world), world[pivot].origin, spin)
        x0, y0 = _local(point(rest), rest[pivot].origin, 0.)
        samples.append((x-x0, y/max(y0, 1e-6), y0))
    a, b = samples
    average = (a[0]+b[0])*.5
    # Only the sagittal projection distinguishes the front and rear panels.
    # At a straight-on view both respond to the same lateral movement.
    s = abs(view.s)
    direction = 1. if view.s >= 0. else -1.
    lead = max(a[0]*direction, b[0]*direction)*direction
    trail = min(a[0]*direction, b[0]*direction)*direction
    length = max(12.*px_per_cm, (a[2]+b[2])*.5)
    # One planted leg keeps the full length; with both knees compressed,
    # gather up the cloth. Keep a little fullness rather than hugging legs.
    compression = min(1., max(.58, max(a[1], b[1]) + .045))
    out = {}
    for bone, extreme in zip(panel_bones, (lead, trail)):
        displacement = (1.-s)*average + s*extreme
        swing = -.88*math.degrees(math.atan2(displacement, length))
        out[bone] = max(-29., min(29., swing))
        out[f'bone.{bone}.scale_y'] = compression
    return out
