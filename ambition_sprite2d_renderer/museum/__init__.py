"""Keep the original drawings and timing inside each animated picture.

These are flat museum prints. The old actors need no runtime rigs.
The source modules identify the commits in the Ambition history.
"""

from PIL import Image, ImageDraw

from . import cart, creator, galwah, gnu_ton, pirates, puppy_slug, shark


def picture(source, size, crop, lab=False, scale=4):
    """Put a fixed window around the whole loop so that the art can move."""
    # Keep the original drawing resolution through publication.
    def scaled(*values):
        return tuple(v * scale for v in values)

    size = scaled(*size)
    w, h = size

    def draw(_row, i, n):
        image = Image.new("RGBA", size)
        pen = ImageDraw.Draw(image)
        # Gilt moulding and a dark velvet liner.
        for inset, color in enumerate(
            (
                "#201326",
                "#a55b31",
                "#ffdf84",
                "#ce8946",
                "#65334a",
                "#391d39",
                "#391d39",
                "#e6a960",
            )
        ):
            pen.rounded_rectangle(
                scaled(inset, inset, w // scale - inset, h // scale - inset), (9 - inset) * scale, color
            )
        for x in (6, w // scale - 6):
            for y in (6, h // scale - 6):
                pen.polygon(
                    [scaled(x + u, y + v) for u, v in ((-5, 0), (0, -5), (5, 0), (0, 5))],
                    "#ffdc84", "#613041", scale,
                )
                pen.ellipse(scaled(x - 2, y - 2, x + 2, y + 2), "#54e6dc")
        # Use the lab palette, pipes and cables from 018b65d2d for the cart.
        for y in range(9 * scale, h - 9 * scale):
            t = y / h
            start, end = (
                ((8, 30, 44), (26, 78, 98)) if lab else ((29, 20, 53), (108, 60, 88))
            )
            pen.line(
                (9 * scale, y, w - 9 * scale - 1, y),
                tuple(round(a + (b - a) * t) for a, b in zip(start, end)),
            )
        if lab:
            for x in range(26, w // scale - 32, 62):
                pen.arc(scaled(x - 40, -28, x + 62, 68), 25, 155, "#102933", 3 * scale)
                pen.line(scaled(x, h // scale - 10, x, 63, x + 20, 43, x + 20, 10), "#2a6c84", 8 * scale)
                pen.line(scaled(x, 68, x, 88), "#70f8e0", 2 * scale)
        frame = source(i, n).crop(scaled(*crop))
        frame.thumbnail((w - 24 * scale, h - 24 * scale), Image.Resampling.LANCZOS)
        image.alpha_composite(frame, ((w - frame.width) // 2, (h - frame.height) // 2))
        return image

    return size, draw


# Each entry selects one scene and its original frame interval in milliseconds.
EXHIBITS = {
    "museum_cart": (
        "First Cart",
        8,
        95,
        *picture(
            lambda i, n: cart.render_frame("roll", i, n),
            (216, 144),
            (0, 0, 192, 128),
            lab=True,
        ),
    ),
    "museum_creator": (
        "The Creator",
        6,
        145,
        *picture(
            lambda i, n: creator.render_frame("idle", i, n),
            (144, 192),
            (28, 24, 148, 192),
        ),
    ),
    "museum_puppy_slug": (
        "Puppy Slug",
        6,
        140,
        *picture(
            lambda i, n: puppy_slug.render_frame("idle", i, n),
            (152, 80),
            (0, 31, 128, 87),
        ),
    ),
    "museum_gnu_ton": (
        "First GNU-ton",
        6,
        120,
        *picture(
            lambda i, n: gnu_ton.draw_frame("rest", i, n), (536, 408), (0, 0, 512, 384), scale=gnu_ton.SUPERSAMPLE
        ),
    ),
}


def crew(left, right):
    """Keep each portrait in its own half of the frame."""
    def pair(i, n):
        canvas = Image.new("RGBA", (256 * pirates.SCALE, 128 * pirates.SCALE))
        for x, role in ((0, left), (128, right)):
            canvas.alpha_composite(pirates.draw_character(role, i, n), (x * pirates.SCALE, 8 * pirates.SCALE))
        return canvas

    return picture(pair, (280, 152), (0, 0, 256, 128))


EXHIBITS.update({
    "museum_galwah": (
        "Galwah at the Lectern", 8, 110, *picture(galwah.theorem, (96, 120), (12, 0, 84, 96)),
    ),
    "museum_shark": (
        "Burning Flying Shark", 8, 90, *picture(shark.fly, (216, 152), (0, 0, 192, 128)),
    ),
    "museum_watch": ("The First Watch", 6, 120, *crew("pirate_lookout", "pirate_navigator")),
    "museum_command": ("Chain of Command", 6, 120, *crew("pirate_admiral", "pirate_quartermaster")),
})
