"""Two rows of walk studies. Only the last pair moves.

The first three pairs are editable SVG drawings from the original painters.
The fourth pair uses the white coat and the first fighter's wrench.
"""

from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw

from ...authoring.draw_recorder import rasterize_svg

SIZE = (400, 496)
STUDIES = (
    ("puppets", "Jointed puppets", "alice_puppet", "bob_puppet"),
    ("tailors", "Coat and tool belt", "alice_tailored", "bob_tailored"),
    ("satchels", "Satchels", "alice_satchel", "bob_satchel"),
    ("ivory", "White coat and wrench", "alice_white", "bob_wrench"),
    ("stride", "In step", None, None),
)


def study(name, height):
    svg = Path(__file__).with_name(name + ".svg").read_text()
    size = (720, 640) if name == "bob_wrench" else (512, 512)
    sheet = rasterize_svg(svg, size)
    figure = sheet.crop(sheet.getbbox())
    return figure.resize(
        (round(figure.width * height / figure.height), height), Image.Resampling.LANCZOS
    )


@lru_cache(maxsize=1)
def walking_pair():
    """Use one fixed window per actor to keep the foot motion in the frame."""
    from ...targets.characters import alice_v2, bob

    with TemporaryDirectory() as tmp:
        alice = alice_v2.AliceSheet(
            alice_v2.build(Path(tmp), preview_rows=["walk"]), rows=["walk"]
        )
        return [
            (
                alice.render_frame("walk", i, 8).crop((260, 352, 408, 576)),
                bob.render_frame("walk", i, 8).crop((88, 72, 248, 288)),
            )
            for i in range(8)
        ]


def panel(index, alice, bob):
    def draw(_row, i, _n):
        w, h = SIZE
        image = Image.new("RGBA", SIZE, "#201830")
        pen = ImageDraw.Draw(image)
        for y in (0, h - 10):
            for offset, color in enumerate(
                ("#301831", "#8a4d34", "#ffd68b", "#c78440", "#75402f")
            ):
                pen.rectangle((0, y + 2 * offset, w, y + 2 * offset + 1), color)
        height = 126 + 20 * index
        pair = (
            (study(alice, height), study(bob, height)) if alice else walking_pair()[i]
        )
        for baseline, ink, ground, portrait in zip(
            (230, 476), ("#5bccca", "#ecad54"), ("#648397", "#936659"), pair
        ):
            # A brass line links the five panels at foot level.
            for radius, fill in (
                (110, "#352744"),
                (105, ink),
                (103, "#352744"),
                (98, ground),
            ):
                cy = baseline - 110
                pen.ellipse(
                    (200 - radius, cy - radius, 200 + radius, cy + radius), fill
                )
            pen.line((0, baseline, w, baseline), ink, 3)
            pen.ellipse((125, baseline - 7, 275, baseline + 6), "#171326")
            if index < len(STUDIES) - 1:
                for x in (344, 364):
                    pen.line(
                        [
                            (x, baseline - 104),
                            (x + 12, baseline - 92),
                            (x, baseline - 80),
                        ],
                        ink,
                        4,
                    )
            image.alpha_composite(
                portrait, ((w - portrait.width) // 2, baseline - portrait.height)
            )
        if index in (0, len(STUDIES) - 1):
            x = 0 if index == 0 else w - 7
            pen.rectangle((x, 0, x + 6, h), "#cc8741")
        return image

    return draw


EXHIBITS = {
    f"museum_{key}": (
        title,
        8 if alice is None else 1,
        100 if alice is None else 1000,
        SIZE,
        panel(i, alice, bob),
    )
    for i, (key, title, alice, bob) in enumerate(STUDIES)
}
