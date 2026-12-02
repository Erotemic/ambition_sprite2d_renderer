"""Solid normalized-coordinate shapes shared by infrastructure backdrop cards."""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw
from .artkit import Art


class SceneryCanvas:
    """Solid color and cutout geometry in normalized panel coordinates."""

    def __init__(self, art: Art):
        self.n = art.n - 1
        self.image = Image.new('RGBA', (art.n, art.n))
        self.d = ImageDraw.Draw(self.image)

    def pt(self, x, y):
        return round(x*self.n), round(y*self.n)

    def px(self, width):
        return max(1, round(width*self.n))

    def rect(self, x0, y0, x1, y1, color):
        self.d.rectangle((*self.pt(x0, y0), *self.pt(x1, y1)), fill=color)

    def poly(self, points, color):
        self.d.polygon([self.pt(*p) for p in points], fill=color)

    def line(self, points, color, width=.001):
        self.d.line([self.pt(*p) for p in points], fill=color,
                    width=self.px(width), joint='curve')

    def oval(self, x, y, rx, ry, color):
        self.d.ellipse((*self.pt(x-rx,y-ry), *self.pt(x+rx,y+ry)), fill=color)

    def rail(self, y, h, body, highlight, shadow):
        self.rect(-.02, y, 1.02, y+h, body)
        self.rect(-.02, y, 1.02, y+.002, highlight)
        self.rect(-.02, y+h-.002, 1.02, y+h, shadow)

    def layer(self):
        a = np.asarray(self.image, dtype=np.float32)
        a[:,:,3] /= 255.
        return a
