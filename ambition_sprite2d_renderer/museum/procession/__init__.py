"""The Ascent of Sprite. Each figure comes from the design on the plaque.

The first three pairs are walk frames from the original painters. Each SVG
names its source revision. The fourth pair uses the two courier drawings and the wrench
drawings. The last two pairs use their own rigs in profile.
"""

from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw

from ...authoring.draw_recorder import rasterize_svg

SIZE = (640, 992)
STUDIES = (
    ("puppets", "Jointed puppets", "alice_puppet", "bob_puppet"),
    ("tailors", "Coat and tool belt", "alice_tailored", "bob_tailored"),
    ("satchels", "Satchels", "alice_satchel", "bob_satchel"),
    ("ivory", "Coat and wrench", "alice_white", "bob_wrench"),
    ("courier", "Long coat and long scarf", None, None),
    ("stride", "In step", None, None),
)


def study(name):
    if name == "alice_teal":
        # The original teal courier is the reference drawing for the Alice rig.
        svg = (Path(__file__).resolve().parents[3] / "assets/alice.svg").read_text()
        svg = svg.replace('width="128" height="128"', 'width="512" height="512"', 1)
    else:
        svg = Path(__file__).with_name(name + ".svg").read_text()
    size = (720, 640) if name == "bob_wrench" else (512, 512)
    return rasterize_svg(svg, size)


def profiles(key, alice, bob):
    if key == "courier":
        # These rigs turn to the side for the run.
        from ...targets.characters import alice_v2, bob as mechanic

        with TemporaryDirectory() as tmp:
            rigs = alice_v2.build(Path(tmp), preview_rows=["run"])
            sheet = alice_v2.AliceSheet(rigs, rows=["run"])
            return sheet.render_frame("run", 0, 8), mechanic.render_frame("run", 0, 8)
    if key == "stride":
        from ...targets.characters import alice_v3, bob_v2

        a = alice_v3.AliceDocument(["walk"], "side")
        b = bob_v2.BobDocument(["walk"], "side")
        return a.render_at("walk", 0.5), b.render_at("walk", 0.0)
    return study(alice), study(bob)


def panel(index, key, alice, bob):
    def draw(_row, frame, _n):
        w, h = SIZE
        image = Image.new("RGBA", SIZE, "#f1dfbd")
        pen = ImageDraw.Draw(image)
        height = 252 + 36 * index
        for y in (0, h - 20):
            for offset, color in enumerate(("#301831", "#8a4d34", "#ffd68b", "#c78440", "#75402f")):
                pen.rectangle((0, y + 4 * offset, w, y + 4 * offset + 3), color)
        drawings = profiles(key, "alice_teal" if key == "ivory" and frame else alice, bob)
        for baseline, ink, original in zip((464, 944), ("#28716e", "#a36422"), drawings):
            pen.line((0, baseline, w, baseline), ink, 8)
            figure = original.crop(original.getbbox())
            width = round(figure.width * height / figure.height)
            still = figure.resize((width, height), Image.Resampling.LANCZOS)
            image.alpha_composite(still, ((w - width) // 2, baseline - height + 1))
        if index in (0, len(STUDIES) - 1):
            x = 0 if index == 0 else w - 14
            pen.rectangle((x, 0, x + 13, h), "#cc8741")
        return image

    return draw


EXHIBITS = {
    f"museum_{key}": (title, *((2, 8000) if key == "ivory" else (1, 100)), SIZE, panel(i, key, alice, bob))
    for i, (key, title, alice, bob) in enumerate(STUDIES)
}
