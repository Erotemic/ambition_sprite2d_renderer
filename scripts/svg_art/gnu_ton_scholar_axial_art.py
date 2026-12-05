#!/usr/bin/env python3
"""GNU-ton's front and rear views, using the three-quarter design's materials.

`near` is the anatomical right (quill) side, `far` the left (Principia).
A rear view reverses screen sides, never the identities of the equipment.
Every garment, limb and implement is attached to the existing named bones.
These are drawn axial views, not squashed or flipped three-quarter sprites.
"""
from __future__ import annotations

from pathlib import Path
import math
import svgkit as svg
from svgkit import ellipse as E, line as L, path as P, smooth as S
from gnu_ton_scholar_villain_art import (
    C, INK, W, H, CENTER_X, GROUND_Y, DEST, piece, decoration, swap, along_joint, coat_upper_sleeve,
)

X = CENTER_X - 44


def joints(back: bool):
    j = {"pelvis": (X,322), "neck": (X,179), "head_top": (X,89),
         "wig_queue": (X,144), "wig_queue_tip": (X,209),
         "star_halo": (X,62), "star_halo_tip": (X,37)}
    for side in ("near", "far"):
        q = side == "near"
        sign = (1 if back else -1) * (1 if q else -1)
        for name, (dx,y) in {
            "shoulder": (38,211), "elbow": (56,260),
            "wrist": (65,228) if q else (51,300),
            "hip": (17,322), "knee": (23,379), "ankle": (24,434),
        }.items():
            j[f"{side}_{name}"] = (X+sign*dx, y)
        j[f"tail_{side}"] = (X+sign*23,303)
        j[f"tail_{side}_tip"] = (X+sign*30,397)
    return j


def ax(points, sign=1, center=X):
    return S([(center+sign*p[0], p[1], *p[2:]) for p in points])


def fold(points, sign=1, center=X):
    return [(center+sign*p[0],p[1]) for p in points]


def gold_button(x,y,r=3.7):
    return [E(x,y,r,r,C["gold_dark"],INK,1.0),
            E(x-.5,y-.7,r*.72,r*.72,C["gold"]),
            E(x-1.0,y-1.3,r*.30,r*.30,C["gold_light"])]


def leg(j, side, back):
    s = 1 if j[f"{side}_hip"][0] > X else -1
    q = along_joint(j[f"{side}_hip"],j[f"{side}_knee"])
    def d(points): return S([q(t,w) for t,w in points])
    piece(side+"_breeches",side+"_leg_u",13,
          d([(-.18,-10),(-.06,-16),(.32,-17),(.75,-13),(1.07,-10),(1.16,0),(1.09,11),(.75,13),(.28,17),(-.09,15)]),C["pants"],[
          P(d([(-.04,7),(.29,13),(.78,10),(1.10,5),(1.12,10),(.72,12),(.30,16),(-.07,14)]),C["pants_dark"]),
          P(d([(.04,-11),(.32,-13),(.69,-9),(.99,-6),(.87,-1),(.49,-4),(.16,-5)]),C["pants_light"]),
          L([q(.93,-8),q(1.02,0),q(.98,8)],C["pants_dark"],1.7)],width=3)
    q = along_joint(j[f"{side}_knee"],j[f"{side}_ankle"])
    piece(side+"_shin",side+"_leg_l",12,
          d([(-.13,-10),(.13,-11),(.33,-12),(.65,-8),(1.1,-7),(1.12,7),(.65,8),(.33,12),(.09,11),(-.13,9)]),C["stocking"],[
          P(d([(-.06,4),(.25,9),(.49,7),(1.1,5),(1.1,0),(.56,2),(.23,3)]),C["stocking_sh"]),
          P(d([(.12,-7),(.33,-8),(.65,-5),(1.03,-3),(.70,-1),(.32,-3)]),C["stocking_light"]),
          L([q(.12,-8),q(.17,0),q(.12,8)],C["stocking_sh"],1.5)],width=2.8)
    x,y = j[f"{side}_ankle"]
    # Toes face the camera in front and away in back. Same sole level.
    def p(points): return ax(points,s,x)
    name = "near_shoe" if side=="near" else "far_foot_art"
    details = [P(p([(-9,430),(4,429),(12,437),(14,441),(3,442),(-9,438)]),C["boot_light"]),
               L(fold([(-13,443),(0,444),(15,443)],s,x),INK,1.6)]
    if not back:
        details += [P(p([(-7,428),(7,428),(8,436),(-8,436)]),C["gold"],INK,1.3),
                    P(p([(-4,430),(4,430),(4,434),(-4,434)]),C["boot"])]
    else:
        details += [L(fold([(0,426),(0,437),(0,442)],s,x),C["coat_dark"],1.5)]
    piece(name,side+"_foot",18,p([(-10,426),(9,426),(12,435),(16,440),(16,445),(9,446),(-13,446),(-16,443),(-14,435)]),C["boot"],details,width=3)


def coat(j, back):
    # Hip-mounted separate skirts. Rear view covers the breeches; front shows
    # the lining and central opening. All hems are the same length as 3/4.
    for side in ("far","near"):
        s=1 if j[f"{side}_hip"][0]>X else -1
        if back:
            outline=[(2,296),(32,296),(36,320),(39,344),(46,371),(51,390),(46,397),(28,402),(5,400),(2,383),(0,338)]
            shadow=[(3,309),(11,310),(16,343),(13,369),(10,395),(5,397),(2,376)]
            light=[(26,305),(32,317),(34,345),(42,370),(46,389),(32,396),(29,372),(23,345),(21,327)]
            hem=[(3,397),(28,399),(46,394)]
        else:
            outline=[(14,296),(32,295),(37,320),(44,353),(52,387),(46,396),(26,401),(10,391),(14,363),(14,329)]
            shadow=[(15,312),(23,315),(23,351),(16,385),(27,396),(13,389),(15,356)]
            light=[(29,307),(34,320),(39,353),(47,386),(40,393),(32,365),(28,337)]
            hem=[(13,389),(27,397),(44,393),(49,387)]
        piece(side+"_coat_tail","tail_"+side,30 if back else 9,ax(outline,s),C["coat"], [
            P(ax(shadow,s),C["coat_dark"]),P(ax(light,s),C["coat_light"]),
            L(fold(hem,s),C["gold"],2.4),
            L(fold([(25,320),(26,348),(32,379)],s),C["coat_edge"],1.35)],width=3)
    piece("pelvis_panel","pelvis",11,ax([(-29,296),(29,296),(34,311),(28,328),(13,334),(0,328),(-13,334),(-28,328),(-34,312)]),C["pants"],[
        P(ax([(-28,303),(-13,300),(-9,317),(0,326),(-13,332),(-29,325)]),C["pants_dark"]),
        L(fold([(0,311),(0,325)]),C["pants_dark"],1.5)],width=1.6)
    piece("neck_base","torso",36,ax([(-15,163),(15,163),(17,194),(9,204),(-15,198)]),C["skin"],[
        P(ax([(-14,178),(9,179),(8,196),(-14,196)]),C["skin_dark"])],width=2.6)
    piece("torso_coat","torso",40,ax([(-19,192),(-35,199),(-45,211),(-42,240),(-35,272),(-33,303),(-24,315),(24,315),(33,303),(35,272),(42,240),(45,211),(35,199),(19,192)]),C["coat"],[
        P(ax([(-43,214),(-32,204),(-29,240),(-26,280),(-23,305),(-32,305),(-37,263)]),C["coat_dark"]),
        P(ax([(19,198),(34,205),(42,216),(35,250),(29,288),(26,307),(17,300),(22,263)]),C["coat_light"]),
        L(fold([(-35,258),(-31,281),(-29,299)]),C["coat_mid"],2.0)],width=3.8)
    if back:
        decoration("coat_back_seams","torso",42,[
            L(fold([(0,198),(0,237),(0,279),(0,304)]),C["coat_dark"],2),
            L(fold([(-27,211),(-17,222),(-15,249),(-21,278),(-23,300)]),C["coat_mid"],1.7),
            L(fold([(27,211),(17,222),(15,249),(21,278),(23,300)]),C["coat_mid"],1.7),
            P(ax([(-18,291),(18,291),(20,301),(16,306),(-16,306),(-20,301)]),C["coat_mid"],INK,2.2),
            L(fold([(-15,294),(15,294)]),C["coat_edge"],1.4),
            *gold_button(X-12,299),*gold_button(X+12,299)])
    else:
        piece("waistcoat","torso",42,ax([(-21,204),(21,204),(22,239),(18,290),(16,311),(9,323),(0,313),(-9,323),(-16,311),(-18,290),(-22,239)]),C["vest"],[
            P(ax([(-18,214),(-10,213),(-11,275),(-8,307),(-10,316),(-15,304),(-18,267)]),C["vest_dark"]),
            P(ax([(8,215),(17,217),(17,247),(13,298),(8,308),(6,273)]),C["vest_light"]),
            L(fold([(0,233),(0,276),(0,309)]),C["vest_dark"],1.5),
            *[p for y in (242,260,278,296) for p in gold_button(X,y)]],width=3.1)
        for side in ("far","near"):
            s=1 if j[f"{side}_hip"][0]>X else -1
            piece(side+"_lapel","torso",44,ax([(17,191),(35,202),(38,212),(26,238),(18,254),(9,239),(13,211)],s),C["coat_mid"],[
                P(ax([(20,197),(33,206),(32,214),(21,237),(17,244),(16,225)],s),C["coat_light"]),
                L(fold([(33,211),(25,231),(18,246)],s),C["gold_dark"],3.1),
                L(fold([(33,210),(25,230),(18,244)],s),C["gold"],1.5)],width=3)
        piece("cravat","torso",45,ax([(-18,184),(0,185),(18,184),(20,197),(12,211),(10,228),(0,237),(-9,225),(-12,211),(-20,197)]),C["linen"],[
            P(ax([(-15,187),(-6,189),(-7,201),(-1,217),(-4,226),(-13,210)]),C["linen_dark"]),
            P(ax([(4,189),(15,188),(16,198),(7,211),(2,206)]),C["wig_light"]),
            L(fold([(-5,201),(1,210),(-1,225)]),C["linen_dark"],1.6)],width=2.5)
        decoration("coat_pin","torso",46,gold_button(X+22,241,3))


def sleeve(j,side,back):
    # Independent sleeve, forearm, linen cuff and hand. Same wrist owns the
    # prop and grip, with fixed depth ordering within each view. In the rear
    # view the implements are carried in front of the body (away from the
    # camera), and the elbows are nearer than the raised forearms. Keep the
    # cuff and hand visible at the end of each forearm; the upper sleeve
    # covers their overlapping elbow end, not the other way around.
    shoulder,elbow,wrist=[j[f"{side}_{k}"] for k in ("shoulder","elbow","wrist")]
    coat_upper_sleeve(side, shoulder, elbow, 46.2 if side=="far" else 47, 13.6)
    def d(pts): return S([q(t,w) for t,w in pts])
    q=along_joint(elbow,wrist)
    z = 44 if back else (53 if side == "far" else 79)
    prop_z = (25 if side == "far" else 26) if back else (56 if side == "far" else 82)
    hand_z = 45.5 if back else (56.8 if side == "far" else 84)
    piece(side+"_arm_lower",side+"_arm_l",z,d([(-.15,-10),(.14,-12),(.66,-10),(.82,-13),(1.05,-12),(1.07,12),(.84,13),(.62,9),(.15,12),(-.13,10)]),C["coat"],[
        P(d([(.01,-7),(.30,-9),(.72,-6),(.93,-8),(.91,-2),(.65,0),(.23,-2)]),C["coat_light"]),
        L([q(.80,-11),q(.80,11)],C["gold"],2.4),*gold_button(*q(.93,6),2.5)],width=3.1)
    piece(side+"_cuff",side+"_arm_l",z+1,d([(.98,-12),(1.16,-10),(1.20,10),(1.01,12)]),C["linen"],[
        L([q(1.10,-8),q(1.14,0),q(1.11,8)],C["linen_dark"],1.3)],width=2.2)
    x,y=wrist
    s=1 if x>X else -1
    def p(pts): return S([(x+s*a,y+b) for a,b in pts])
    if side=="near":
        # Broad, tapered vane with shared palette and inset shaft.
        angle=math.radians(-65 if s>0 else -115)
        ux,uy=math.cos(angle),math.sin(angle)
        def at(t,w): return (x+ux*t-uy*w,y+uy*t+ux*w)
        def f(pts): return S([at(t,w) for t,w in pts])
        piece("quill","near_hand",prop_z,f([(-12,-2),(6,-2),(20,-8),(38,-13),(66,-12),(94,0),(65,9),(40,12),(19,7),(6,2),(-12,2)]),C["feather"],[
            P(f([(14,1),(37,1),(66,0),(91,0),(65,8),(40,10),(19,6)]),C["linen_dark"]),
            L([at(-11,0),at(92,0)],C["shaft"],2.1),
            *[L([at(t,0),at(t+9,sgn*w)],C["feather_line"],1.15) for t,w in ((24,7),(40,9),(56,7),(71,4)) for sgn in (-1,1)]],width=2.5,extra=' data-rig-opacity="prop.quill" data-rig-default="1"')
    else:
        # The hand covers the lower fore-edge. The back view sees the plain
        # back cover, rather than the orbit decoration on the front cover.
        def b(pts): return p([(a,b-14) for a,b in pts])
        details=[P(b([(-15,-51),(-8,-53),(-8,15),(-15,16)]),C["book"]),
                 P(b([(24,-52),(30,-48),(31,13),(25,16)]),C["paper"],INK,1.2),
                 L([(x+s*28,y-63),(x+s*29,y-3)],C["linen_dark"],1.1),
                 P(b([(-7,-48),(20,-48),(23,10),(-5,12)]),C["book_light"]),
                 P(b([(-5,-43),(17,-43),(19,5),(-3,7)]),"none",C["gold"],1.45)]
        if not back:
            details += [E(x+s*7,y-34,9,13,"none",C["gold"],1.7,rot=16*s),
                        E(x+s*7,y-34,3,3,C["gold_light"]),E(x+s*13,y-44,2,2,C["gold_light"]),
                        L([(x+s*0,y-57),(x+s*14,y-57)],C["gold_light"],1.45)]
        else:
            details += [L([(x-s*4,y-61),(x+s*20,y-61)],C["gold_dark"],1.5),
                        L([(x-s*4,y-6),(x+s*20,y-6)],C["gold_dark"],1.5)]
        piece("principia_book","far_hand",prop_z,b([(-16,-52),(23,-54),(30,-49),(32,12),(25,18),(-13,18),(-17,12)]),C["book"],details,width=2.7,extra=' data-rig-opacity="prop.book" data-rig-default="1"')
    piece(side+"_hand_fist",side+"_hand",hand_z,
          p([(-8,-8),(1,-11),(9,-9),(13,-3),(11,5),(6,10),(-4,10),(-11,5),(-12,-2)]),C["skin"],[
          P(p([(-10,1),(-5,5),(4,6),(11,1),(9,7),(4,10),(-5,9),(-10,5)]),C["skin_dark"]),
          P(p([(-7,-6),(1,-9),(8,-6),(7,-2),(0,-3),(-6,0)]),C["skin_light"]),
          L([(x+s*2,y),(x+s*9,y+1)],C["skin_dark"],1.3),
          L([(x+s*1,y+4),(x+s*7,y+5)],C["skin_dark"],1.2)],width=2.2)


def front_face():
    """Turn the established long-faced scholar towards the viewer.

    The three-quarter drawing is the reference: eyes at y=141, the long
    bridge starting at 136.4, tip/nostrils at 161.6/164, thin mouth at 174,
    and the low, broad chin at 191.5. Widths here are frontal widths, not
    the foreshortened distances in that drawing. Use its cheekbone, nose
    and jaw planes, rather than a generic round face with a U-shaped nose.
    """
    outline = ax([(-27,121),(-19,112),(0,109),(19,112),(27,121),
                  (32,135),(33,149),(31,158),(28,168),(26,177),
                  (21,184),(12,189.6),(0,191.5),(-12,189.6),(-21,184),(-26,177),
                  (-28,168),(-31,158),(-33,149),(-32,135)])
    details = [
        # Brow ridge: a broad illuminated plane above the recessed eyes.
        P(ax([(-26,122),(-11,115),(0,118),(12,115),(26,124),
              (18,128),(0,125),(-17,130)]),C["skin_light"]),
        # The hollow below each cheekbone follows the angular mandibular
        # plane. The light remains biased towards the viewer's upper right.
        P(ax([(-30,137),(-23,132),(-14,134),(-12,142),(-19,150),
              (-23,159),(-19,172),(-10,184),(-6,190),(-13,188.8),
              (-23,182),(-29,169),(-32,151)]),C["skin_dark"]),
        P(ax([(27,136),(23,135),(17,138),(20,148),(24,155),(25,162),
              (20,176),(11,187),(13,188),(22,183),(27,173),
              (30,158),(31,145)]),C["skin_dark"]),
        P(ax([(-22,151),(-16,147),(-9,150),(-11,156),(-17,161),(-22,159)]),C["skin_light"]),
        P(ax([(24,149),(16,146),(9,149),(11,155),(17,160),(23,157)]),C["skin_light"]),
        L(fold([(-24,157),(-20,165),(-14,171)]),C["skin_dark"],1.65),
        L(fold([(25,158),(21,165),(16,170)]),C["skin_dark"],1.15),
        # Chin is a distinct, broad plane beneath the thin mouth, not a
        # pointed continuation of a round cheek silhouette.
        P(ax([(-13,181),(-7,183),(7,183),(13,181),(11,187),
              (0,189),(-11,187)]),C["skin_light"]),
        L(fold([(-7,180),(0,180.8),(7,180)]),C["skin_dark"],1.4),
        L(fold([(-12,120),(0,118.5),(12,120)]),C["skin_dark"],1.2),
        L(fold([(-7,115),(0,114.5),(7,115)]),C["skin_dark"],1.1),
        # Long, narrow nasal ridge, tapering to a slightly drooping tip.
        # Keep the bridge soft on its lit side; only the underside and
        # nostrils are outlined. The wings sit above the tip, not at the
        # bottom of a continuous U-shaped line.
        P(ax([(-3.3,135),(-4.4,143),(-5.5,151),(-7.4,158),
              (-7,161.5),(-3.3,162.5),(.0,164.3),(4.4,163),
              (7.1,161),(6.8,157),(4.5,150),(3,141),(3,135)]),C["skin"]),
        P(ax([(-2.9,136),(-4.2,144),(-5.2,152),(-7,158),
              (-5.8,161),(-3.4,160),(-1.8,151),(-1.2,142)]),C["skin_dark"]),
        P(ax([(-.6,137),(1.9,140),(3,149),(4.5,156),(3,160),
              (.4,161),(-1.6,158),(-.8,151)]),C["skin_light"]),
        L(fold([(-3,136.4),(-4.1,143.4),(-4.7,151.4),(-5.7,156.3)]),INK,1.4),
        L(fold([(-6.8,157.4),(-7.4,159.2),(-6.2,161)]),INK,1.25),
        L(fold([(6.8,157.4),(7.4,159.2),(6.2,161)]),C["skin_dark"],1.35),
        L(fold([(-4.4,160.8),(-2.8,163),(0,163.8),(2.8,163),(4.4,160.8)]),INK,1.7),
        L(fold([(-5.4,159.9),(-3.5,160.5)]),INK,1.45),
        L(fold([(3.5,160.5),(5.4,159.9)]),INK,1.45),
        L(fold([(0,166),(0,169)]),C["skin_dark"],1.2),
        L(fold([(-8.7,166.5),(-10.2,170),(-10.4,172.5)]),C["skin_dark"],1.2),
        L(fold([(8.7,166.5),(10.2,170),(10.4,172.5)]),C["skin_dark"],1.0),
    ]
    piece("head_face","head",60,outline,C["skin"],details,width=3.6)


def front_expression():
    """Match the three-quarter open/shut eye sets and thin stern mouth."""
    for state in ("open","shut"):
        shapes=[]
        for sign in (-1,1):
            # Inner corners are just clear of the long nasal bridge. The
            # frontal eye is the unforeshortened near eye of the 3/4 rig.
            x=X+sign*15.5
            y=141.
            def eye(pts):
                return [(x+sign*a,y+b) for a,b in pts]
            if state=="open":
                shapes += [P(S(eye([(-8,0),(-3.8,-3.8),(2.2,-3.5),
                                    (8,1),(2.2,3.6),(-3.8,3.6)])),C["linen"],INK,1.3),
                           E(x,y+.2,3.25,3.35,C["eye"]),
                           E(x+.8,y-.8,.8,.8,C["linen"]),
                           L(eye([(-8,0),(-3.8,-4.2),(2.2,-4.0),(8.5,1)]),INK,2.35),
                           L(eye([(-5.8,-5.7),(1,-7.1),(6,-5.3)]),C["skin_dark"],1.35)]
            else:
                shapes += [L(eye([(-8,0),(.0,3.2),(8,.2)]),INK,2.4)]
            shapes += [L(eye([(8.9,-12.0),(1.8,-11.5),(-7.3,-6.8)]),C["wig_dark"],3.6),
                       L(eye([(-5.7,6.0),(0,7.3),(5.7,5.5)]),C["skin_dark"],1.3)]
        swap("eye_"+state,"head",71,shapes,"eye."+state,state=="open")
    swap("mouth_closed","head",72,[
        L(fold([(-9.8,175.0),(-4.5,173.5),(0,173.1),(4.5,173.5),(9.8,175.0)]),INK,2.2),
        L(fold([(-4.5,178.4),(4.5,178.4)]),C["skin_dark"],1.45)],"mouth.closed",True)


def head(back):
    # Same crown height, chin height and curl sizes as the approved 3/4.
    if back:
        piece("wig_queue","wig_queue",66.5,ax([(-10,164),(10,164),(13,177),(8,185),(11,197),(15,215),(10,230),(0,235),(-10,230),(-15,215),(-11,197),(-8,185),(-13,177)]),C["wig_shadow"],[
            P(ax([(-7,188),(-1,186),(-2,201),(-7,216),(-3,231),(-10,226),(-12,214),(-7,199)]),C["wig"]),
            P(ax([(3,187),(7,192),(11,212),(8,225),(3,230),(4,216),(1,202)]),C["wig_light"]),
            P(ax([(-4,181),(-16,174),(-19,185),(-5,188),(0,183),(5,188),(19,185),(16,174),(4,181)]),C["coat_mid"],INK,2.1),
            E(X,182,4.7,4.7,C["coat_light"],INK,1.6),
            L(fold([(0,192),(-2,209),(0,228)]),C["wig_mid"],1.6)],width=3)
    else:
        # Hanging hair is behind the head and shoulders; neither covers the
        # cravat. Only glimpses of its lower mass appear under the side curls.
        piece("wig_queue","wig_queue",19,ax([(-37,141),(37,141),(40,172),(39,201),(32,221),(24,224),(18,204),(-18,204),(-24,224),(-32,221),(-39,201),(-40,172)]),C["wig_shadow"],[
            L(fold([(-32,170),(-33,198),(-29,216)]),C["wig_mid"],2.4),
            L(fold([(32,170),(33,198),(29,216)]),C["wig_light"],2.4)],width=3)
    piece("wig_back_mass","head",57,ax([(-47,127),(-49,106),(-38,82),(-20,70),(0,76),(20,70),(38,82),(49,106),(47,127),(40,153),(30,171),(-30,171),(-40,153)]),C["wig_shadow"],[
        P(ax([(-44,111),(-38,88),(-19,75),(-6,80),(-12,102),(-30,132),(-40,138)]),C["wig"]),
        P(ax([(9,82),(27,78),(42,99),(41,127),(26,145),(14,133)]),C["wig"])],width=3.4)
    if not back:
        front_face()
    # The peruke consists of two interlocking lobes, with curved shade bands.
    # From behind there is no facial hairline; the locks converge to the queue.
    if back:
        crown=[(-43,147),(-50,124),(-48,101),(-39,82),(-22,68),(-9,69),(0,77),(9,69),(22,68),(39,82),(48,101),(50,124),(43,147),(27,167),(0,181),(-27,167)]
    else:
        crown=[(-42,145),(-48,131),(-51,116),(-47,99),(-39,82),(-21,68),(-9,69),(0,79),(9,69),(21,68),(39,82),(47,99),(51,116),(48,131),(42,145),(30,132),(23,122),(13,114),(0,118),(-13,114),(-23,122),(-30,132)]
    details=[]
    for s in (-1,1):
        if back:
            details += [P(ax([(3,79),(18,74),(35,86),(45,105),(44,128),(31,150),(10,173),(18,147),(24,125),(21,106),(9,94)],s),C["wig_mid"]),
                P(ax([(3,85),(14,81),(29,95),(33,115),(25,139),(9,161),(17,135),(19,115),(13,99)],s),C["wig_light"]),
                L(fold([(16,87),(34,109),(29,135),(10,165)],s),C["wig_dark"],1.5)]
        else:
            details += [P(ax([(3,81),(17,73),(35,85),(45,106),(44,130),(35,137),(35,118),(27,101),(16,93),(5,96)],s),C["wig_shadow"]),
                P(ax([(10,78),(23,75),(37,91),(42,105),(34,99),(22,87),(11,86)],s),C["wig_light"]),
                P(ax([(6,99),(19,99),(30,110),(33,125),(26,119),(17,113),(7,112)],s),C["wig_light"]),
                L(fold([(6,87),(22,91),(35,104),(41,124)],s),C["wig_mid"],1.65)]
    details += [L(fold([(0,79),(0,91),(0,106),(0,117 if not back else 146)]),C["wig_dark"],1.55)]
    piece("wig_crown","head",66,ax(crown),C["wig"],details,width=3.4)
    # Both sides have the original three rolled curls. Draw with the same
    # crescent and nested spiral language, not generic circular hair blobs.
    for s in (-1,1):
        for i,(dx,y,rx,ry) in enumerate(((39,143,15,14.8),(39,166,15,14.5),(37,188,14,14))):
            x=X+s*(dx+(2 if not back else 0))
            def at(pts): return [(x+s*a*rx,y+b*ry) for a,b in pts]
            name=f"wig_curl_{i}" if s==-1 else f"wig_curl_opposite_{i}"
            piece(name,"head",67+i*.1,S(at([(-.90,-.60),(-.40,-.98),(.28,-.97),(.88,-.61),(1,.14),(.66,.81),(-.05,1),(-.76,.64),(-1,.04)])),C["wig_shadow"],[
                P(S(at([(-.76,-.46),(-.32,-.82),(.29,-.79),(.73,-.43),(.69,.17),(.34,.58),(-.25,.57),(-.51,.31),(-.44,-.13),(-.13,-.32),(.25,-.20),(.35,.05),(.17,.25),(-.07,.16),(.05,-.02),(-.08,-.10),(-.25,.10),(-.19,.39),(.26,.43),(.59,.14),(.55,-.37),(.05,-.58),(-.48,-.43)])),C["wig"]),
                L(at([(-.76,-.41),(-.28,-.73),(.31,-.66),(.64,-.39),(.61,.11)]),C["wig_light"],2.6),
                L(at([(.73,.22),(.40,.65),(-.20,.64),(-.53,.29),(-.44,-.14),(-.13,-.33),(.25,-.20),(.35,.05),(.16,.23),(-.06,.15)]),C["wig_dark"],1.65)],width=2.6)
    if not back:
        front_expression()


def draw(back=False):
    svg.configure(dx=44,dy=32,ink=INK,ow=1.55,colors=C)
    j=joints(back)
    for side in ("far","near"):
        leg(j,side,back)
    coat(j,back)
    head(back)
    for side in ("far","near"):
        sleeve(j,side,back)
    view="Back" if back else "Front"
    return svg.document(size=(W,H),design="gnu-ton-scholar-v5-"+view.lower(),
        layer_id="scholar-"+view.lower(),label="GNU-ton Scholar - "+view,
        comment=["<!-- Axial view with anatomical quill and Principia hand identities. -->"],
        joints=svg.joints_layer(j)).replace('data-rig-opacity="eye.shut"', 'data-rig-opacity="eye.shut" data-rig-editor-visibility="editor-only" style="display:none"')


def main():
    for view in ("front","back"):
        path=DEST.with_name(f"gnu_ton_scholar_{view}.svg")
        path.write_text(draw(view=="back"),encoding="utf8")
        print(f"wrote {path}")

if __name__=="__main__": main()
