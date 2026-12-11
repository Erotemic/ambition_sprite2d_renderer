"""Chitin art shared by hermit crab relatives.

The overlapping plates come from the hermit crab's original limb painter.
Radius, distal taper and colors select different exoskeleton forms.
"""
from ...authoring.common_draw import draw_curve as curve


def pinch_rows(rows, frame_ms, startup, recovery):
    return [
        ('attack_side', startup + 2 + recovery, frame_ms) if row[0] == 'attack_side' else row
        for row in rows
        if row[0] != 'windup'
    ]


def pinch_sample(frame, startup):
    """Close the claw on the first active frame and hold it for two frames."""
    if frame < startup - 1:
        return 'windup', frame, startup - 1
    if frame < startup + 4:
        return 'attack_side', frame - startup + 2, 6
    return 'idle', 0, 6


def chitin_section(c, length, radius, color, highlight, shade, joint, ink,
                   *, taper=.63):
    r = radius
    tip = r * taper
    def C(c, pts, fill, edge=ink, w=1.9):
        curve(c, pts, fill, edge, w)
    C(c,[(-r,-4),(-r-2,3),(-r,length*.5),(-tip,length+3),(-2,length+6),
         (2,length+6),(tip,length+3),(r,length*.5),(r+2,4),(r,-4),
         (r*.5,-7),(-r*.5,-7),(-r,-4)],color,ink,1.7)
    C(c,[(-r+2,0),(-r+1,length*.35),(-tip,length*.72),(-tip+1,length),
         (-2,length*.62),(-r+5,length*.3),(-r+5,1),(-r+5,-2),(-r+3,-2),(-r+2,0)],highlight,None)
    c.line([(r-2,2),(r-2,length*.42),(tip-1,length-2)],shade,2.)
    c.line([(-tip,length-4),(tip,length-4)],joint,1.3)

