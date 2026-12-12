"""Attention Head: a hovering optical drone from the Weights.

The red optic is nested in a beveled dark-plum housing. Two independent
rotor pods keep it aloft; a short antenna reports lock state, and four
reticle brackets close into a square lock around whatever it has attended to.
The eye, shell, rotors, brackets and projectile are reusable runtime parts,
not a flattened frame effect. Its death settles into a crashed broken shell.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import sys
from typing import List

from ambition_sprite2d_renderer.authoring.rig import lerp as _lerp, clamp, smoothstep
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.rig import add, rotate_point
from ...authoring.sheet_build import build_sheet
from ...core.measure import body_metrics_for_box
from . import _art_cast_kit as K
from ...authoring.part_scene import PartScene

TARGET_NAME = "attention_head"
FRAME_SIZE = (96, 96)
ROWS = (*K.ENEMY_ROWS, ("optic_pulse", 20, 50))
LOOPS = {"idle", "walk"}
# Preserve the original 56 x 49 logical body contract. Rotor guards and the
# reticle are visual appendages, not an enlargement of the drone's core body.
BODY_BOX = (20.0, 24.0, 76.0, 73.0)

ACTOR_METADATA = K.enemy_metadata(
    TARGET_NAME, "Attention Head", "Drone", "Small", "Light", "Float",
    ["eye", "floating", "machine", "targeting", "rotor"],
    "A hovering optical drone from the Weights in the Neural dimension. Its red iris tracks a target inside a dark, "
    "beveled sensor housing. Twin rotors keep it aloft while four illuminated reticle brackets close as it focuses "
    "and fires a compact energy bolt.",
)
ACTOR_METADATA["tags"] = ["enemy", "neural", "machine", "attention_head"]

INK = "#201b2c"
SHELL = "#39354d"
SHELL_DARK = "#252338"
SHELL_LIGHT = "#77758e"
SHELL_HI = "#b4b1c8"
METAL = "#56556f"
METAL_DARK = "#343249"
METAL_HI = "#c1bfd0"
LENS_DARK = "#2b1e32"
SCLERA = "#eee9e8"
SCLERA_SHADE = "#b9b3bd"
IRIS = "#df294c"
IRIS_DARK = "#941c3a"
IRIS_LIGHT = "#ff7186"
PUPIL = "#211526"
BRACKET = "#ff536c"
BRACKET_HI = "#ff9baa"
CYAN = "#75dbe6"
CYAN_DARK = "#327c91"


@dataclass(frozen=True)
class Pose:
    x: float = 0.0
    y: float = 0.0
    tilt: float = 0.0
    gaze: float = 0.0
    focus: float = 0.0
    blink: float = 0.0
    rotor: float = 0.0
    rotor_blur: float = 0.0
    recoil: float = 0.0
    bolt: float = 0.0
    death: float = 0.0


def _track(t: float, keys) -> float:
    if t <= keys[0][0]:
        return keys[0][1]
    for (ta, a), (tb, b) in zip(keys, keys[1:]):
        if t <= tb:
            return _lerp(a, b, smoothstep((t - ta) / (tb - ta)))
    return keys[-1][1]


def _rgba(color: str, alpha: float = 1.0):
    color = color.lstrip("#")
    return (int(color[0:2], 16), int(color[2:4], 16), int(color[4:6], 16), round(255 * clamp(alpha)))


def pose(animation: str, i: int, n: int) -> Pose:
    t = K.phase(i, n, animation in LOOPS)
    cyc = math.tau * t
    if animation == "idle":
        return Pose(
            y=1.1 * math.sin(cyc), tilt=1.8 * math.sin(cyc),
            gaze=2.0 * math.sin(cyc * .5), focus=.12,
            rotor=cyc * 3.5, rotor_blur=.58,
        )
    if animation == "walk":
        return Pose(
            y=1.7 * math.sin(cyc * 2.0), tilt=4.5 * math.sin(cyc),
            gaze=2.8 * math.sin(cyc * .5 + .5), focus=.08,
            rotor=cyc * 4.6, rotor_blur=.76,
        )
    if animation == "notice":
        alert = _track(t, [(0.0, 0.0), (.35, 1.0), (.72, .92), (1.0, .82)])
        return Pose(
            y=-2.0 * alert, tilt=-2.0 * alert, gaze=4.5 * alert,
            focus=alert, rotor=cyc * 5.0, rotor_blur=.9,
        )
    if animation == "windup":
        focus = .9 + .07 * math.sin(cyc * 2.0)
        return Pose(
            x=-1.8 * t, y=-1.5 - .7 * math.sin(cyc * 2.0), tilt=-4.0,
            gaze=5.0, focus=focus, rotor=cyc * 9.0, rotor_blur=1.0,
        )
    if animation == "attack_side":
        launch = smoothstep((t - .20) / .64)
        recoil = math.sin(math.pi * clamp((t - .16) / .5))
        return Pose(
            x=-2.0 * recoil, y=-1.0 * recoil, tilt=-5.0 * recoil,
            gaze=5.2, focus=1.0, rotor=cyc * 8.0,
            rotor_blur=1.0, recoil=recoil, bolt=launch,
        )
    if animation == "optic_pulse":
        focus = _track(i, [(0, .85), (6, 1.), (9, .74), (19, .12)])
        recoil = _track(i, [(0, 0.), (5, 0.), (6, 1.), (12, 0.)])
        return Pose(
            x=-3.0 * recoil, y=-1.0 * recoil, tilt=-6.0 * recoil,
            gaze=5.2 * focus, focus=focus, rotor=cyc * 8.0,
            rotor_blur=.75 + .25 * focus, recoil=recoil,
        )
    if animation == "hit":
        flinch = math.sin(math.pi * t)
        return Pose(
            x=-3.0 * flinch, y=1.0 * flinch,
            tilt=13.0 * math.sin(cyc * 2.0) * flinch,
            gaze=-1.0 * flinch, focus=.25,
            blink=.95 * flinch, rotor=cyc * 2.0,
            rotor_blur=.25 + .2 * (1.0 - flinch), recoil=flinch,
        )
    if animation == "death":
        d = smoothstep(t)
        return Pose(
            x=4.0 * math.sin(t * math.pi), y=14.0 * d * d, tilt=92.0 * d,
            gaze=-2.0 * d, focus=0.0, blink=clamp((t - .2) * 2.6),
            rotor=cyc * 4.2 + 55.0 * d, rotor_blur=0.8 - .55 * d,
            recoil=d, death=d,
        )
    raise ValueError(f"unknown Attention Head animation: {animation}")


def _part(scene: PartScene, name: str, key, at, degrees: float, draw) -> None:
    with scene.part(name, key=(name, key), at=at, degrees=degrees):
        if not scene.cached:
            draw(scene)


def _shell(scene: PartScene, fade: float) -> None:
    ink = _rgba(INK, fade)
    shell = _rgba(SHELL, fade)
    dark = _rgba(SHELL_DARK, fade)
    light = _rgba(SHELL_LIGHT, fade)
    hi = _rgba(SHELL_HI, fade)
    metal = _rgba(METAL, fade)
    # Rounded housing: the square visual language belongs to the reticle, not the drone body.
    scene.oval((0, 0), 20.8, 18.9, shell, ink, 1.8)
    scene.poly([(-16.5,-12.5),(-8.5,-17.0),(7.5,-17.0),(15.5,-11.5),(16.8,-3.2),(13.4,7.5),(4.8,15.2),(-8.2,14.2),(-16.0,7.2),(-18.0,-2.8)], shell, ink, 1.25)
    scene.poly([(-14.5,-11.6),(-7.5,-15.1),(6.5,-15.3),(13.2,-10.8),(10.0,-9.8),(-2.0,-10.6),(-12.0,-8.5)], light, None)
    scene.poly([(-17.0,4.0),(-10.0,8.6),(0.0,10.6),(11.0,8.2),(17.0,3.0),(14.6,11.2),(8.0,15.1),(-8.0,14.5),(-15.7,9.0)], dark, None)
    scene.poly([(-10.8,-15.0),(8.8,-15.1),(13.0,-10.8),(3.6,-8.8),(-8.0,-9.6)], _rgba(METAL_DARK, fade), None)
    # Curved side cheek plates give thickness without making the silhouette read as a square panel.
    scene.poly([(-17.8,-3.5),(-14.2,-8.5),(-11.3,-7.0),(-12.0,5.2),(-16.0,8.0),(-18.9,2.5)], metal, ink, .8)
    scene.poly([(17.8,-3.5),(14.2,-8.5),(11.3,-7.0),(12.0,5.2),(16.0,8.0),(18.9,2.5)], _rgba(METAL_DARK, fade), ink, .8)
    for x in (-14.6, 14.6):
        scene.disk((x, -1.8), 1.35, _rgba(METAL_HI, fade), ink, .5)
        scene.disk((x, -1.8), .52, dark, None)
    # Lower cooling slots are cut into the shell, not floating decoration.
    for x in (-5.2, 0.0, 5.2):
        scene.line([(x-1.2, 12.8), (x+1.2, 12.8)], _rgba("#a7a3bb", fade), .78)
    scene.line([(-9.8,-14.6),(-0.3,-16.1),(8.8,-14.4)], hi, .65)


def _wreck(p: Pose, i: int, n: int):
    """Impact, a short settling bounce, then a persistent solid wreck."""
    c = PartScene(sys.modules[__name__], subpixel=True)
    u = (i-n//2)/max(1,n-1-n//2)
    bounce = 3.0*math.sin(math.pi*u)
    center = (48.0+2*(1-u), 53.0-bounce)
    angle = _lerp(24.,-8.,smoothstep(u))
    def world(local): return add(center,rotate_point(local,angle))
    # Bent lift arms, one snapped loose, and their inert rotor hardware.
    for side,label in ((-1,"far"),(1,"near")):
        a = world((side*14,-8))
        b = (center[0]+side*(27+4*u), 65-3*(1-u))
        delta=(b[0]-a[0],b[1]-a[1]); length=math.hypot(*delta)
        degrees=math.degrees(math.atan2(delta[1],delta[0]))
        def arm(q,L=length):
            q.poly([(0,-2),(L*.45,-2),(L*.52,2),(L-2,1),(L,3),(L*.45,5),(0,2)],METAL_DARK,INK,1.)
            q.line([(1,-1),(L*.45,-1),(L*.52,3),(L-3,2)],METAL_HI,.8)
        _part(c,"wreck_arm_"+label,round(length,3),a,degrees,arm)
        def rotor(q,side=side):
            q.oval((0,0),8,5,SHELL_DARK,INK,1.1)
            q.oval((0,-.4),6,3.6,METAL,METAL_DARK,.8)
            q.disk((0,0),2.1,SHELL_LIGHT,INK,.7)
            q.poly([(-1,-1),(-7,-5),(-9,-3),(-3,1)],METAL_HI,INK,.7)
            q.poly([(1,1),(5,1),(7,4),(4,3)],METAL,INK,.7)
        _part(c,"wreck_rotor_"+label,label,b,side*12*(1-u),rotor)
    _part(c,"wreck_shell",(),center,angle,lambda q:_shell(q,1.))
    def lens(q):
        q.disk((0,0),15.2,INK,METAL_HI,1.25)
        q.disk((0,0),12.9,METAL_DARK,SHELL_LIGHT,.9)
        q.disk((0,0),10.9,"#484257",INK,.8)
        q.poly([(-9,-6),(-3,-10),(3,-8),(0,-2),(-6,1)],"#6f697c",None)
        q.poly([(0,-2),(7,-6),(10,1),(5,9),(-2,7)],"#302b40",None)
        q.line([(-9,-7),(-3,-3),(0,-2),(4,4),(7,9)],INK,1.65)
        q.line([(-3,-3),(-1,3),(-6,8)],INK,1.15)
        q.line([(0,-2),(5,-4),(10,-2)],INK,1.1)
        q.line([(-8,-7),(-3,-4),(1,-3)],METAL_HI,.75)
        q.poly([(12,-10),(17,-8),(14,-4),(18,0),(12,3),(10,-1)],INK,None)
        q.line([(14,-6),(17,-3),(20,-2)],"#b98454",1.15)
        q.line([(14,-4),(16,1),(20,2)],"#9389ab",.95)
        q.line([(-17,5),(-12,9),(-15,15)],INK,1.5)
    _part(c,"wreck_lens",(),center,angle,lens)
    def fragment(q):
        q.poly([(-3,-2),(2,-3),(4,1),(0,3)],METAL,INK,.7)
        q.line([(-2,-1),(1,-2)],METAL_HI,.65)
    _part(c,"wreck_debris",(),(22-2*u,70),-25+35*u,fragment)
    return c.finish()


def _draw_frame(animation: str, i: int, n: int):
    p = pose(animation, i, n)
    if animation == "death" and i >= n//2:
        return _wreck(p, i, n)
    scene = PartScene(sys.modules[__name__], subpixel=True)
    cx, cy = 48.0 + p.x, 50.0 + p.y
    fade = 1.0
    optic_fade = max(0.0, 1.0 - 1.25 * p.death)
    body_angle = p.tilt

    def world(local):
        return add((cx, cy), rotate_point(local, body_angle))

    # Rotor arms and the far rotor sit behind the sensor housing.
    for side, label in ((-1.0, "far"), (1.0, "near")):
        root = world((side * 12.0, -12.5 + 2.0*p.death))
        rotor = world((side * (28.0 - 5.0*p.death), -24.0 + 4.0*p.death))
        detach = p.death
        arm_dx = 16.0 - 3.0*detach
        arm_dy = -11.5 + 2.0*detach
        arm_fade = fade * (1.0 - .16 * detach)
        def arm_art(c, side=side, a=arm_fade, dx=arm_dx, dy=arm_dy):
            c.poly([(0,-2.6),(side*(dx-.8),dy-.5),(side*dx,dy+2.5),(side*2.0,1.0)],
                   _rgba(METAL_DARK,a), _rgba(INK,a), 1.0)
            c.poly([(side*1.0,-2.0),(side*(dx-1.8),dy+.4),(side*(dx-1.0),dy+1.8),(side*2.0,-.4)],
                   _rgba(METAL,a), None)
            c.line([(side*1.0,-1.5),(side*(dx-1.3),dy+1.0)], _rgba(METAL_HI,a), .8)
            c.disk((side*(dx-1.0),dy+.7),1.25,_rgba(METAL,a),_rgba(INK,a),.65)
        _part(scene, f"rotor_arm_{label}", (label, round(arm_fade,2), round(detach,3)), root, body_angle, arm_art)
        def pod_art(c, a=arm_fade):
            c.oval((0,0),8.0,5.8,_rgba(SHELL_DARK,a),_rgba(INK,a),1.1)
            c.oval((0,-.3),6.1,4.25,_rgba(METAL,a),_rgba(METAL_DARK,a),.8)
            c.line([(-4.7,-1.8),(4.7,-1.8)],_rgba(METAL_HI,a),.75)
            c.disk((-5.0,1.8),.65,_rgba(SHELL_HI,a),None)
            c.disk((5.0,1.8),.65,_rgba(SHELL_HI,a),None)
        _part(scene, f"rotor_pod_{label}", (label, round(arm_fade,2)), rotor, body_angle, pod_art)
        blade_angle = p.rotor * (1.0 if side < 0 else -1.0) + 90.0 + body_angle
        def blur_art(c, a=arm_fade, blur=p.rotor_blur):
            c.oval((0,0),10.0,3.25,_rgba("#c4c1d8",a*.12*blur),None)
            c.oval((0,0),8.6,2.2,_rgba("#e4e0f0",a*.10*blur),None)
        _part(scene, f"rotor_blur_{label}", (label, round(arm_fade,2), round(p.rotor_blur,2)), rotor, blade_angle, blur_art)
        def blade_art(c, a=arm_fade, blur=p.rotor_blur):
            blade = _rgba("#a9a7bd", a * (1.0 - .12*blur))
            edge = _rgba(INK, a)
            hi = _rgba("#ece9f3", a * (1.0 - .2*blur))
            for angle in (0, 180):
                pts = [rotate_point(q, angle) for q in [(-1.3,-1.8),(-2.1,-4.6),(-1.8,-7.6),(0,-8.7),(1.8,-7.6),(2.1,-4.6),(1.3,-1.8)]]
                c.poly(pts, blade, edge, .85)
                c.line([rotate_point((-.4,-3.2),angle),rotate_point((.2,-9.3),angle)],hi,.75)
        _part(scene, f"rotor_blade_{label}", (label, round(arm_fade,2), round(p.rotor_blur,2)), rotor, blade_angle, blade_art)
        def hub_art(c, a=arm_fade):
            c.disk((0,0),2.3,_rgba(SHELL_LIGHT,a),_rgba(INK,a),.75)
            c.disk((0,0),.85,_rgba(CYAN,a),_rgba(CYAN_DARK,a),.4)
        _part(scene, f"rotor_hub_{label}", (label, round(arm_fade,2)), rotor, body_angle, hub_art)

    # The antenna stem is behind the shell; its red sensor cap remains visible.
    antenna_root = world((-9.5,-14.0))
    antenna_tip = world((-12.5,-25.0))
    if p.death:
        antenna_tip = add(antenna_tip, (-3.0*p.death, 5.0*p.death))
    def antenna_art(c):
        c.disk((0,0),2.0,_rgba(METAL_DARK,fade),_rgba(INK,fade),.75)
        c.line([(0,0),(-3.0,-10.8)],_rgba(INK,fade),2.1)
        c.line([(-.5,-1.0),(-3.0,-9.7)],_rgba(METAL_HI,fade),.8)
    _part(scene,"antenna",round(fade,2),antenna_root,body_angle,antenna_art)

    # Main optical housing and its independent surface details.
    _part(scene,"shell",round(fade,2),(cx,cy),body_angle,lambda c:_shell(c,fade))
    def shell_badge(c):
        c.poly([(-7,-17),(0,-18),(7,-17),(5,-14),(-5,-14)],_rgba(METAL_DARK,fade),_rgba(INK,fade),.65)
        c.disk((0,-15.7),1.15,_rgba(BRACKET,fade),None)
        c.line([(-3,16),(3,16)],_rgba(SHELL_HI,fade),.7)
    _part(scene,"shell_badge",round(fade,2),(cx,cy),body_angle,shell_badge)

    # A recessed lens, pale glass, and a layered red iris. The pupil and glint
    # are independent tracks, so gaze changes do not repaint the shell.
    _part(scene,"eye_socket",round(fade,2),(cx,cy),body_angle,lambda c:(
        c.disk((0,0),15.2,_rgba(INK,fade),_rgba(METAL_HI,fade),1.25),
        c.disk((0,0),13.3,_rgba(METAL_DARK,fade),_rgba(SHELL_LIGHT,fade),.85),
        c.disk((0,0),11.7,_rgba(LENS_DARK,fade),_rgba(INK,fade),.75)))
    def sclera_art(c):
        c.oval((0,0),10.6,10.1,_rgba(SCLERA,optic_fade),_rgba(INK,optic_fade),.8)
        c.poly([(-8,-4),(-5,-9),(3,-10),(8,-5),(2,-6),(-4,-5)],_rgba(SCLERA_SHADE,optic_fade*.55),None)
    _part(scene,"eye_sclera",round(optic_fade,2),(cx,cy),body_angle,sclera_art)
    eye_center = world((p.gaze,0.0))
    def iris_art(c):
        c.disk((0,0),7.35,_rgba(IRIS_DARK,optic_fade),_rgba(INK,optic_fade),.7)
        c.disk((0,0),6.55,_rgba(IRIS,optic_fade),None)
        c.disk((0,0),4.85,_rgba(IRIS_LIGHT,optic_fade*.38),None)
        for a in range(0,360,45):
            r0,r1=4.7,6.0
            q0=rotate_point((0,-r0),a); q1=rotate_point((0,-r1),a)
            c.line([q0,q1],_rgba(IRIS_DARK,optic_fade*.75),.7)
    _part(scene,"eye_iris",round(optic_fade,2),eye_center,body_angle,iris_art)
    pupil_rx = 2.7 - .65*p.focus
    def pupil_art(c):
        c.oval((0,.2),pupil_rx,4.25,_rgba(PUPIL,optic_fade),_rgba(IRIS_DARK,optic_fade),.55)
    _part(scene,"eye_pupil",(round(optic_fade,2),round(p.focus,2)),eye_center,body_angle,pupil_art)
    def glint_art(c):
        c.oval((-2.2,-2.8),1.45,1.8,_rgba("#fff8f5",optic_fade),None)
        c.disk((2.2,1.9),.7,_rgba("#fff8f5",optic_fade*.8),None)
    _part(scene,"eye_glint",round(optic_fade,2),eye_center,body_angle,glint_art)
    if animation == "optic_pulse" and p.recoil > .08:
        bloom = p.recoil
        _part(scene, "optic_flash", round(bloom, 2), eye_center, body_angle, lambda c: (
            c.disk((0, 0), 7.0 * bloom, _rgba(IRIS_LIGHT, .68 * bloom), None),
            c.disk((2, 0), 3.4 * bloom, _rgba("#fff0ed", bloom), None),
        ))

    # The lid is normally a slim armored brow. It closes over the optic on a
    # hit or shutdown rather than shrinking the entire eye artwork.
    if p.blink > .04:
        lid_drop = 18.0 * p.blink
        def lid_art(c):
            c.poly([(-11,-11),(-8,-13),(8,-13),(11,-11),(10,-11+lid_drop),
                    (5,-10+lid_drop),(-5,-10+lid_drop),(-10,-11+lid_drop)],
                   _rgba(SHELL,fade),_rgba(INK,fade),1.0)
            c.line([(-7,-11),(0,-12),(7,-11)],_rgba(SHELL_HI,fade),.7)
        _part(scene,"eye_lid",(round(fade,2),round(p.blink,2)),(cx,cy),body_angle,lid_art)

    # Four independent illuminated brackets close around the optic as focus
    # increases. Their asymmetrical ticks make the lock state readable at 1x.
    dx = dy = 21.5 - 4.5*p.focus
    bracket_alpha = optic_fade
    for sx,sy,name in ([(-1,-1,"tl"),(1,-1,"tr"),(1,1,"br"),(-1,1,"bl")] if bracket_alpha > .01 else []):
        at = world((sx*dx,sy*dy))
        col = _rgba(BRACKET,bracket_alpha*(.78+.22*p.focus))
        hi = _rgba(BRACKET_HI,bracket_alpha*(.55+.35*p.focus))
        def bracket_art(c,sx=sx,sy=sy,col=col,hi=hi):
            c.line([(0,-sy*5.5),(0,0),(-sx*5.5,0)],col,1.45)
            c.line([(0,-sy*5.5),(0,0),(-sx*5.5,0)],hi,.65)
            c.disk((0,0),.8,hi,None)
        _part(scene,f"reticle_{name}",(name,round(p.focus,2),round(bracket_alpha,2)),at,body_angle,bracket_art)

    # Side status lamps sit inside the cheek plates, distinct from the red eye.
    for side,label in [(-1.0,"left"),(1.0,"right")]:
        at=world((side*16.0,5.0))
        lamp = CYAN if p.focus < .65 else BRACKET_HI
        def lamp_art(c,lamp=lamp):
            c.oval((0,0),1.6,2.25,_rgba(METAL_DARK,fade),_rgba(INK,fade),.55)
            c.disk((0,-.1),.85,_rgba(lamp,fade),None)
        _part(scene,f"status_{label}",(label,lamp,round(fade,2)),at,body_angle,lamp_art)

    # Antenna cap is last among the body details so it reads as an indicator.
    tip_intensity = optic_fade * (.42 + .58*p.focus)
    def antenna_tip_art(c):
        c.disk((0,0),2.2,_rgba(INK,fade),_rgba(METAL_HI,fade),.7)
        c.disk((0,0),1.35,_rgba(BRACKET,tip_intensity),None)
        c.disk((-.45,-.55),.48,_rgba(BRACKET_HI,tip_intensity),None)
    _part(scene,"antenna_tip",round(tip_intensity,2),antenna_tip,body_angle,antenna_tip_art)

    if p.death > .2:
        crack = smoothstep((p.death - .2) / .8)
        def shell_crack(c):
            c.line([(-7.0,-5.0),(-2.0,-1.0),(5.0,2.0),(8.0,7.0)], _rgba(INK,.8*crack), 1.0)
            c.line([(-2.5,-9.0),(1.0,-3.0),(4.2,-1.0)], _rgba(METAL_HI,.6*crack), .75)
            c.line([(-8.0,5.0),(-3.0,3.0),(2.0,8.0)], _rgba(METAL_HI,.55*crack), .7)
        _part(scene, "shell_crack", round(crack,2), (cx,cy), body_angle, shell_crack)
    if p.death > .55:
        def broken_optic(c):
            c.line([(-6.8,-5.8),(6.8,5.8)], _rgba(INK,.78), 1.15)
            c.line([(-6.2,5.8),(6.2,-5.2)], _rgba(INK,.78), 1.15)
        _part(scene, "broken_optic", (), eye_center, body_angle, broken_optic)

    # A short red-white bolt, kept inside the 96px frame. The gameplay
    # projectile remains an engine-owned action; this is its authored visual.
    if p.bolt > .02:
        bx = cx + 19.0 + 15.0*p.bolt
        by = cy + 1.0 - 1.0*p.recoil
        def bolt_art(c):
            c.line([(-8,0),(-3,0)],_rgba(IRIS_LIGHT,.65),1.0)
            c.poly([(-3,-2.2),(1,-3.1),(5,0),(1,3.1),(-3,2.2)],_rgba(IRIS,fade),_rgba(INK,fade),.8)
            c.poly([(-1,-1.1),(1,-1.5),(3,0),(1,1.5),(-1,1.1)],_rgba("#fff0ed",fade),None)
        _part(scene,"bolt",round(p.bolt,2),(bx,by),0.0,bolt_art)

    # On shutdown, three small metal/electrical fragments leave the housing.
    if p.death > .16:
        for k,(local,vec) in enumerate([((-16,-5),(-1,-.7)),((10,-13),(1,-.5)),((4,15),(.3,1.0))]):
            pos = add(world(local), (vec[0]*9*p.death, vec[1]*10*p.death))
            a = fade * clamp((p.death-.12)*2.2)
            def fragment_art(c,a=a,k=k):
                c.poly([(-2,-1),(1,-2),(3,0),(0,2)],_rgba(METAL_HI if k==1 else SHELL_LIGHT,a),_rgba(INK,a),.65)
                c.line([(-1,0),(1,0)],_rgba(BRACKET_HI,a),.55)
            _part(scene,f"death_fragment_{k}",(k,round(a,2)),pos,body_angle+vec[0]*35*p.death,fragment_art)

    return scene.finish()


TRACK_PARENTS = {
    "wreck_lens": "wreck_shell",
    "wreck_arm_far": "wreck_shell",
    "wreck_arm_near": "wreck_shell",
    "wreck_rotor_far": "wreck_arm_far",
    "wreck_rotor_near": "wreck_arm_near",
    "shell_badge": "shell",
    "eye_socket": "shell",
    "eye_sclera": "eye_socket",
    "eye_iris": "eye_socket",
    "eye_pupil": "eye_iris",
    "eye_glint": "eye_iris",
    "optic_flash": "eye_socket",
    "eye_lid": "shell",
    "antenna": "shell",
    "antenna_tip": "antenna",
    "rotor_arm_far": "shell",
    "rotor_pod_far": "rotor_arm_far",
    "rotor_blade_far": "rotor_pod_far",
    "rotor_blur_far": "rotor_pod_far",
    "rotor_hub_far": "rotor_pod_far",
    "rotor_arm_near": "shell",
    "rotor_pod_near": "rotor_arm_near",
    "rotor_blade_near": "rotor_pod_near",
    "rotor_blur_near": "rotor_pod_near",
    "rotor_hub_near": "rotor_pod_near",
    "reticle_tl": "shell",
    "reticle_tr": "shell",
    "reticle_br": "shell",
    "reticle_bl": "shell",
    "status_left": "shell",
    "status_right": "shell",
}


def _render_frame(animation: str, i: int, n: int):
    return _draw_frame(animation, i, n)


def render(out_dir: str | Path, **opts) -> List[Path]:
    del opts
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    transform = {}
    outputs = build_sheet(
        target=TARGET_NAME,
        rows=ROWS,
        render_fn=_render_frame,
        out_dir=out_dir,
        frame_size=FRAME_SIZE,
        auto_crop=False,
        actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w, h: body_metrics_for_box(BODY_BOX, w, h),
        animation_key_map={name: name for name, _frames, _ms in ROWS},
        pose_bodies="authored",
        tween_rows=["idle", "walk"],
        parts=True,
        frame_transform_out=transform,
        track_parents=TRACK_PARENTS,
    )
    part_outputs = publish_rig_flipbook(
        TARGET_NAME, ROWS, _render_frame, outputs, transform, out_dir,
        tween_rows=["idle", "walk"], track_parents=TRACK_PARENTS,
    )
    keys = ("spritesheet", "yaml", "ron", "actor", "preview", "canonical", "canonical_transparent")
    return [Path(outputs[k]) for k in keys if outputs.get(k)] + list(part_outputs.values())


TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
