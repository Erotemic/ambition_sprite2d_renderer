"""Geometry for continuous painted quadruped limbs, not an anatomy template.

The character owns the joint locations, cross sections, pose timing, colors,
foot shapes and all torso/head artwork. These helpers use the existing curve
and IK primitives and the existing Frame silhouette compositor.
"""
from ...core.curves import bezier
from ...authoring.rig import add, sub, mul, unit, perp, two_bone_ik_points, rotate_point


def path(points):
    """Consecutive cubic controls, starting with a single initial point."""
    assert (len(points)-1) % 3 == 0
    result = [points[0]]
    for i in range(1, len(points), 3):
        result.extend(bezier(result[-1], *points[i:i+3], n=12)[1:])
    return result


def paint(pen, points, color, body=True):
    pen.poly(path(points), color, body=body)


def sweep(points, widths):
    """A continuous contour through authored half-widths at bone landmarks.

    Average adjacent unit normals at the joints, then curve each side through
    its sections. No per-segment outline or round joint disk is baked in.
    """
    normals = [perp(unit(sub(b,a))) for a,b in zip(points,points[1:])]
    normals = [normals[0]] + [unit(add(a,b)) for a,b in zip(normals,normals[1:])] + [normals[-1]]
    def side(sign):
        return [add(p,mul(n,sign*w)) for p,n,w in zip(points,normals,widths)]
    def smooth(side):
        result = [side[0]]
        for i,(a,b) in enumerate(zip(side,side[1:])):
            prior = side[max(0,i-1)]
            after = side[min(len(side)-1,i+2)]
            result.extend(bezier(a,add(a,mul(sub(b,prior),1/6)),sub(b,mul(sub(after,a),1/6)),b,n=10)[1:])
        return result
    return smooth(side(1)) + smooth(side(-1))[::-1]


def articulated(root, foot, lengths, distal, bend, pitch=0.):
    """Fixed-length upper/lower chain ending in a separately angled foot.

    Return the reachable joint, ankle and foot. Distal is the rest vector
    ankle -> foot, in the same units as the bone lengths.
    """
    offset = rotate_point(distal,pitch)
    joint, ankle = two_bone_ik_points(root,sub(foot,offset),*lengths,bend=bend,
                                     fold_margin=.1,extension_margin=.1)
    return joint, ankle, add(ankle,offset)
