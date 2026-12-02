"""Human cervical column, clavicles and trapezius on one shared surface.

The throat recedes underneath the jaw; the posterior neck fans into the
upper back earlier than the sternum expands forward. No separate trapezius
sprite, screen-space shoulder hump or new animation joint is required.
"""
from __future__ import annotations

from dataclasses import replace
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
    # Give the sternum a shallow convex rib-cage profile rather than
    # a narrow shoulder followed by a sudden front-facing chest panel.
    # The existing anterior bust field remains independent of this loft.
    chest_gain = (.42 if fig.female else 1.35)*k
    chest = replace(torso_keys[4], rzf=torso_keys[4].rzf+chest_gain)
    ribs = replace(torso_keys[5], rzf=torso_keys[5].rzf+.42*chest_gain)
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
             square: float = 2., center: float | None = None) -> RingKey:
        # Keep the middle of the section between its actual surfaces.
        # A rearward anatomical centroid is useful for oval necks.
        if center is None:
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
    # Broaden the upper rib cage on one smooth, rounded shoulder shelf.
    # The front and rear profiles grow at the same time as the transverse
    # width, so the three-quarter support does not neck in below the cap.
    span = chest.y - join_y
    shoulder_y = min(join_y + .65*span, max(join_y + .28*span, fig.y_sh + 1.8*k))
    shoulder_rx = max(base_width, shoulder_width * 1.035)
    upper = []
    for height, width_fraction, front_fraction, back_fraction, square in (
            (.35, .54, .33, .50, 2.15),
            (.70, .88, .65, .83, 2.30),
            (1., 1., .85, .95, 2.40)):
        upper.append(ring(lerp(join_y, shoulder_y, height),
                          lerp(base_width, shoulder_rx, width_fraction),
                          lerp(base_front, chest_front, front_fraction),
                          lerp(base_back, chest_back, back_fraction), square,
                          center=lerp(neck[-1].cz,chest.cz,front_fraction)))
    upper.append(ring(lerp(shoulder_y, chest.y, .50),
                      (max(shoulder_rx, chest.rx)+.45*k if fig.female
                       else lerp(shoulder_rx, chest.rx, .13)),
                      lerp(base_front, chest_front, .96),
                      lerp(base_back, chest_back, .97), lerp(2.40,chest.sq,.5),
                      center=lerp(neck[-1].cz,chest.cz,.96)))
    source = Loft([*neck, *upper, chest, ribs, *torso_keys[6:]], list(bumps),
                  shape_preserving=True, forward_bumps=list(forward_bumps))
    # The neck bottom remains the legacy sleeve/audit reference height. It
    # overlaps the torso, but its visible lower stroke stops at the join.
    return (LoftSpan(source, top.y, old_base.y),
            LoftSpan(source, join_y, source.bottom))
