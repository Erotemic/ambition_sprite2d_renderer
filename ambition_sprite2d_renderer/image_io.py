"""Read generated images within the renderer's texture budget, and give their
edges a colour that the game can filter."""
from pathlib import Path

from PIL import Image
from PIL.PngImagePlugin import PngInfo

MAX_TEXTURE_SIDE = 16384


def configure_generated_image_reads() -> None:
    """Generated pages can fill one maximum-size texture."""
    Image.MAX_IMAGE_PIXELS = MAX_TEXTURE_SIDE * MAX_TEXTURE_SIDE


#: The highest alpha at which a pixel's stored colour is not reliable. Eight
#: bits of premultiplied colour cannot hold the hue of a pixel this clear, so
#: a resize leaves white or a random hue in it. The value is the best of 0 to 96
#: on published pages, against a blend in premultiplied colour: a lower one
#: leaves more light dots, and a higher one darkens the glows.
FAINT = 24


def settle_edge_colours(image: Image.Image) -> Image.Image:
    """`image` with a true colour in each clear or faint pixel at an edge.

    The game filters a texture before it applies the alpha, so the colour of a
    clear pixel shows on the edge beside it: a white one makes a light dot and
    a black one makes a dark line. Each pixel of alpha `FAINT` or less takes
    the mean colour of the firmer pixels that touch it, weighted by alpha. Where
    none touches it, a faint pixel keeps its colour and a clear one is black.
    The alpha and all firmer pixels do not change, so a second call changes
    nothing."""
    import numpy as np

    if image.mode != "RGBA" or image.getchannel("A").getextrema()[0] > FAINT:
        return image
    pixels = np.array(image)
    alpha = pixels[..., 3]
    firm = np.where(alpha > FAINT, alpha, 0).astype(np.uint32)
    if not firm.any():
        return image
    summed = np.zeros((image.height + 2, image.width + 2, 4), np.uint32)
    summed[1:-1, 1:-1, :3] = pixels[..., :3] * firm[..., None]
    summed[1:-1, 1:-1, 3] = firm
    summed = summed[:-2] + summed[1:-1] + summed[2:]
    summed = summed[:, :-2] + summed[:, 1:-1] + summed[:, 2:]
    taken = (alpha <= FAINT) & (summed[..., 3] > 0)
    weight = summed[taken][:, 3:]
    pixels[taken, :3] = (summed[taken][:, :3] + weight // 2) // weight
    pixels[(alpha == 0) & ~taken] = 0
    return Image.fromarray(pixels, "RGBA")


#: The PNG text entry of a sheet whose four channels are data for a shader and
#: not a colour with its cover.
CHANNELS = "ambition:channels"


def save_channels(image: Image.Image, path: Path) -> None:
    """Save `image` as four channels of data. No later step reads its alpha as
    cover, so a channel keeps its value where the alpha is 0."""
    entry = PngInfo()
    entry.add_text(CHANNELS, "data")
    image.save(path, pnginfo=entry)


def holds_channels(image: Image.Image) -> bool:
    """Whether an opened PNG was saved by `save_channels`."""
    return image.info.get(CHANNELS) == "data"


def settle_png(path: Path) -> bool:
    """Settle the edges of an unpacked picture on disk. Return whether it changed.

    Do not use this on a packed page: the packer settles each frame on its own,
    so that no frame takes a colour from the next one."""
    with Image.open(path) as opened:
        if opened.mode != "RGBA" or holds_channels(opened):
            return False
        image = opened.copy()
    settled = settle_edge_colours(image)
    if settled.tobytes() == image.tobytes():
        return False
    settled.save(path)
    return True
