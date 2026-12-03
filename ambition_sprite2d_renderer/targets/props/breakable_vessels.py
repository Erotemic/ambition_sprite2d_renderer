"""Publish the intact vessels for breakable prop placements."""

from PIL import Image

from ...authoring.sheet_build import build_sheet
from ...core.draw import blending_draw


def clay_jar():
    image = Image.new("RGBA", (72, 80))
    draw = blending_draw(image)
    draw.ellipse((12, 60, 60, 76), fill="#503128")
    draw.ellipse((7, 23, 65, 73), fill="#593325")
    draw.ellipse((11, 24, 61, 68), fill="#b96544")
    draw.arc((13, 26, 58, 66), 115, 265, fill="#edab74", width=3)
    draw.arc((13, 32, 62, 68), 30, 146, fill="#8b4632", width=5)
    draw.rectangle((22, 10, 50, 30), fill="#9c5038")
    draw.ellipse((17, 4, 55, 19), fill="#65372a")
    draw.ellipse((21, 7, 51, 14), fill="#412b26")
    draw.arc((19, 5, 53, 17), 10, 169, fill="#efb279", width=2)
    draw.arc((9, 18, 63, 51), 7, 173, fill="#31534b", width=4)
    draw.arc((9, 22, 63, 53), 11, 169, fill="#73a384", width=2)
    for x, y in [(18, 49), (26, 52), (35, 53), (44, 52), (52, 49)]:
        draw.polygon([(x, y - 3), (x + 2, y), (x, y + 3), (x - 2, y)], fill="#355951")
    return image


def glass_flask():
    image = Image.new("RGBA", (54, 96))
    draw = blending_draw(image)
    outline = [(20, 5), (34, 5), (34, 40), (49, 67), (49, 83),
               (44, 91), (10, 91), (5, 83), (5, 67), (20, 40)]
    draw.polygon(outline, fill=(101, 166, 169, 85))
    draw.line(outline + [outline[0]], fill="#477e86", width=3)
    draw.polygon([(9, 72), (20, 70), (35, 73), (45, 72), (45, 83),
                  (40, 88), (14, 88), (9, 83)], fill=(50, 158, 143, 157))
    draw.line([(8, 75), (18, 73), (35, 76), (46, 75)], fill=(143, 225, 203, 180), width=2)
    draw.line([(23, 17), (23, 40), (10, 65), (10, 71)], fill=(213, 250, 245, 212), width=3)
    draw.line([(32, 44), (44, 67), (44, 79)], fill=(103, 196, 204, 218), width=2)
    draw.rounded_rectangle((17, 4, 37, 12), radius=3, fill=(110, 186, 193, 175), outline="#487b84", width=2)
    draw.arc((16, 3, 38, 10), 190, 349, fill="#b8ece8", width=2)
    draw.ellipse((19, 78, 22, 81), outline="#ccf4df", width=1)
    return image


def stave_barrel():
    image = Image.new("RGBA", (72, 82))
    draw = blending_draw(image)
    draw.polygon([(13, 15), (58, 15), (65, 30), (65, 57), (56, 75),
                  (16, 75), (7, 57), (7, 30)], fill="#4a3028")
    for x, width, color in [(9, 9, "#744b37"), (18, 10, "#9d6847"),
                             (28, 12, "#b67c50"), (40, 10, "#976248"), (50, 12, "#755140")]:
        draw.polygon([(x + 4, 17), (x + width - 3, 17), (x + width, 32),
                      (x + width, 54), (x + width - 3, 74), (x + 3, 74), (x, 53), (x, 32)],
                     fill=color)
        draw.line([(x + 4, 21), (x + 2, 34), (x + 3, 64)], fill="#c99461", width=1)
    draw.ellipse((13, 6, 59, 25), fill="#654530", outline="#47332e", width=2)
    draw.ellipse((17, 9, 55, 20), fill="#82583a")
    draw.line([(23, 12), (46, 16)], fill="#c09158", width=2)
    for y in (31, 59):
        band = [(7, y - 5), (21, y), (51, y), (65, y - 5)]
        draw.line(band, fill="#353943", width=6)
        draw.line([(x, y - 2) for x, y in band], fill="#81818b", width=1)
        for x in (17, 33, 49, 57):
            draw.ellipse((x, y - 1, x + 2, y + 1), fill="#a1a1a4")
    return image


def vessel(target, frame_size, idle):
    def render(out_dir, **_):
        output = build_sheet(
            target=target, rows=[("idle", 1, 400)], render_fn=lambda *_: idle(),
            out_dir=out_dir, frame_size=frame_size, auto_crop=False, trim=True,
        )
        return [output[key] for key in (
            "canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "preview",
        )]
    return {"render": render}


TARGETS = {
    "fracture_olive_jar": vessel("fracture_olive_jar", (72, 80), clay_jar),
    "fracture_glass_flask": vessel("fracture_glass_flask", (54, 96), glass_flask),
    "fracture_stave_barrel": vessel("fracture_stave_barrel", (72, 82), stave_barrel),
}
