"""Human cervical column, clavicles and trapezius on one shared surface.

The throat recedes underneath the jaw; the posterior neck fans into the
upper back earlier than the sternum expands forward. No separate trapezius
sprite, screen-space shoulder hump or new animation joint is required.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Sequence

from .geometry import Bump, Loft, LoftSpan, RingKey, lerp
from .family import face_construction

if TYPE_CHECKING:
    from .body import Figure


def neck_and_girdle(fig: Figure, top: RingKey, old_base: RingKey,
                    torso_keys: Sequence[RingKey], shoulder_width: float,
                    neck_radius: float, bumps: Sequence[Bump],
                    forward_bumps: Sequence[Bump]) -> tuple[Loft, Loft]:
    """Resolve anatomical skin with the original head and shoulder sockets.

    Construct in body coordinates. The front and rear depths are absolute
    surface landmarks, not a symmetric radius. A single shape-preserving
    spline is shared by the articulated neck and torso (overlapping spans).
    """
    k = fig.k
    strength = fig.spec.body.trapezius
    # Keep the buried upper ring intact; bespoke heads and head rotation
    # still use the same attachment. The visible throat is inset and the
    # base flares rearward, rather than the whole neck leaning forward.
    join_y = torso_keys[0].y
    chest = torso_keys[4]
    yf = fig.chin + .18 * (join_y - fig.chin)
    top_front, top_back = top.cz + top.rzf, top.cz - top.rzb
    chest_front, chest_back = chest.cz + chest.rzf, chest.cz - chest.rzb
    throat_front = top_front - .65*k
    # At the visible nape the cervical column is narrower than the
    # shoulder girdle, even when the buried top ring is quite deep.
    throat_back = max(top_back + .85*k, chest_back + 2.8*k)
    base_front = throat_front + .75*k
    base_back = lerp(throat_back, chest_back, .32 + .19*strength)
    base_width = neck_radius * (1.03 + .10*strength)

    def ring(y: float, width: float, front: float, back: float,
             square: float = 2.) -> RingKey:
        # Keep the middle of the section between its actual surfaces.
        # A rearward anatomical centroid is useful for oval necks.
        center = lerp(back, front, .47)
        return RingKey(y, width, front-center, center-back, 0., center, square)

    neck = [top]
    if face_construction(fig.spec) == "smooth":
        # Ease the nape in under the back of the jaw, rather than forming
        # a sharp step as the occiput meets a straight cervical tube.
        y = fig.fy(.82)
        r = fig.head.section(y)
        back = max(r.cz-r.rzb-.020*fig.hh, throat_back-.050*fig.hh)
        # Stay buried at the front of the neck until the chin recedes.
        front = lerp(top_front, throat_front, .58)
        neck.append(ring(y, neck_radius*.92, front, back))
    neck += [ring(yf, neck_radius*.91, throat_front, throat_back),
            ring(join_y, base_width, base_front, base_back)]
    # Width rises as the trapezius joins the clavicle and deltoid. Front
    # depth stays shallow at shoulder height; the back is already broad.
    # Use a fraction of the neck-to-chest span to avoid crossing keys on
    # short-necked/heavy builds or the long-necked crew family.
    span = chest.y - join_y
    upper = []
    for (height, width_factor, front_fraction, back_fraction, square) in (
            (.23, .71, .15, .44, 2.04),
            (.49, .95, .36, .78, 2.12),
            (.73, 1.02, .68, .98, 2.24)):
        # Mild posterior fullness near the shoulder blades, vanishing at
        # the rib-cage ring. The trapezius knob never moves the skeleton.
        back = lerp(base_back, chest_back, back_fraction) - .65*k*strength*(1-height)
        upper.append(ring(join_y + height*span,
                          max(base_width, shoulder_width*width_factor),
                          lerp(base_front, chest_front, front_fraction), back, square))
    source = Loft([*neck, *upper, *torso_keys[4:]], list(bumps),
                  shape_preserving=True, forward_bumps=list(forward_bumps))
    # The neck bottom remains the legacy sleeve/audit reference height. It
    # overlaps the torso, but its visible lower stroke stops at the join.
    return (LoftSpan(source, top.y, old_base.y),
            LoftSpan(source, join_y, source.bottom))
