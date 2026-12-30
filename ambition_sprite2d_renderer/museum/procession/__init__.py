"""Show each old drawing beside a walk in the same costume.

The first three pairs are editable SVG drawings from the original painters.
The fourth pair uses the white coat and the first fighter's wrench.
The fifth pair uses the idle and walk frames of the courier and the mechanic.
The last pair is the present one, and it only walks.
"""

from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw

from ...authoring.draw_recorder import rasterize_svg

SIZE = (512, 496)
STUDIES = (
    ("puppets", "Jointed puppets", "alice_puppet", "bob_puppet"),
    ("tailors", "Coat and tool belt", "alice_tailored", "bob_tailored"),
    ("satchels", "Satchels", "alice_satchel", "bob_satchel"),
    ("ivory", "White coat and wrench", "alice_white", "bob_wrench"),
    ("courier", "Long coat and long scarf", None, None),
    ("stride", "In step", None, None),
)


@lru_cache(maxsize=8)
def study(name, height):
    svg = Path(__file__).with_name(name + ".svg").read_text()
    size = (720, 640) if name == "bob_wrench" else (512, 512)
    sheet = rasterize_svg(svg, size)
    return fit_study(sheet, height)


def fit_study(sheet, height):
    figure = sheet.crop(sheet.getbbox())
    return figure.resize(
        (round(figure.width * height / figure.height), height), Image.Resampling.LANCZOS
    )


@lru_cache(maxsize=1)
def present_pair():
    """Alice and Bob as they are now, at the height of the other walkers."""
    from ...targets.characters import alice_v3, bob_v2

    sheet = alice_v3.AliceSheet(["walk"])
    rows = ([sheet.render_frame("walk", i, 8) for i in range(8)], [bob_v2.render_frame("walk", i, 8) for i in range(8)])

    def fit(frames, height):
        # One window for the row keeps the foot motion in the frame.
        boxes = [f.getbbox() for f in frames]
        box = (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))
        size = round((box[2] - box[0]) * height / (box[3] - box[1])), height
        return [f.crop(box).resize(size, Image.Resampling.LANCZOS) for f in frames]

    return list(zip(fit(rows[0], 206), fit(rows[1], 212)))


@lru_cache(maxsize=len(STUDIES))
def walking_pair(alice_style, bob_style):
    """Use one fixed window per actor to keep the foot motion in the frame."""
    from ...targets.characters import alice_v2, bob, procession_looks

    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        rigs = alice_v2.build(root / "base", preview_rows=["walk"])
        bob_options = {}
        if alice_style:
            # Each rig writes its own side.svg.
            (root / "alice").mkdir()
            (root / "bob").mkdir()
            rigs = procession_looks.dress_alice(alice_style, root / "alice", rigs)
            bob_options["view_doc"] = procession_looks.dress_bob(bob_style, root / "bob")
        alice = alice_v2.AliceSheet(rigs, rows=["walk"])
        return [
            (
                alice.render_frame("walk", i, 8).crop((260, 346, 408, 576)),
                bob.render_frame("walk", i, 8, **bob_options).crop((88, 72, 248, 288)),
            )
            for i in range(8)
        ]


def medallion(image, pen, x, baseline, ink, ground, portrait):
    cy = baseline - 110
    for radius, fill in ((110, "#352744"), (105, ink), (103, "#352744"), (98, ground)):
        pen.ellipse((x - radius, cy - radius, x + radius, cy + radius), fill)
    pen.ellipse((x - 75, baseline - 7, x + 75, baseline + 6), "#171326")
    image.alpha_composite(portrait, (x - portrait.width // 2, baseline - portrait.height))


@lru_cache(maxsize=1)
def courier_studies():
    from ...targets.characters import alice_v2, bob

    with TemporaryDirectory() as tmp:
        rigs = alice_v2.build(Path(tmp) / "base", preview_rows=["idle"])
        alice = alice_v2.AliceSheet(rigs, rows=["idle"])
        return (fit_study(alice.render_frame("idle", 0, 8), 190),
                fit_study(bob.render_frame("idle", 0, 8), 190))


def panel(index, key, alice, bob):
    @lru_cache(maxsize=1)
    def subjects():
        if key == "stride":
            return (None, None), present_pair()
        stills = courier_studies() if key == "courier" else (study(alice, 190), study(bob, 190))
        return stills, walking_pair(alice, bob)

    def draw(_row, i, _n):
        w, h = SIZE
        image = Image.new("RGBA", SIZE, "#201830")
        pen = ImageDraw.Draw(image)
        for y in (0, h - 10):
            for offset, color in enumerate(
                ("#301831", "#8a4d34", "#ffd68b", "#c78440", "#75402f")
            ):
                pen.rectangle((0, y + 2 * offset, w, y + 2 * offset + 1), color)
        stills, walks = subjects()
        for baseline, ink, ground, still, walker in zip(
            (230, 476), ("#5bccca", "#ecad54"), ("#648397", "#936659"), stills, walks[i]
        ):
            pen.line((0, baseline, w, baseline), ink, 3)
            if still:
                medallion(image, pen, w // 4, baseline, ink, ground, still)
            x = 3 * w // 4 if still else w // 2
            medallion(image, pen, x, baseline, ink, ground, walker)
        if index in (0, len(STUDIES) - 1):
            x = 0 if index == 0 else w - 7
            pen.rectangle((x, 0, x + 6, h), "#cc8741")
        return image

    return draw


EXHIBITS = {
    f"museum_{key}": (
        title,
        8,
        100,
        SIZE,
        panel(i, key, alice, bob),
    )
    for i, (key, title, alice, bob) in enumerate(STUDIES)
}
