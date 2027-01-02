"""How a character of the cast fills its portrait: from the top of its hair or hat, not from a box that is guessed for each one."""
from dataclasses import dataclass

from PIL import Image

from ....authoring.portrait import FaceGuide, render_framed_portrait
from ....authoring.portrait_faces import FACE_SIZE

HEADROOM = .05                  # the space over the head, as a part of the height of the portrait
FACE_ROOM = .03                 # the same in the picture of the face alone, which a match panel shows
UNDER_CHIN = .10                # what that picture shows under the chin, as a part of the head


@dataclass(frozen=True)
class Framing:
    """Where the head is on the frame of a character, in the pixels of that frame."""
    frame: tuple
    x: float
    crown: float
    chin: float

    @classmethod
    def of(cls, picture, frame, x, chin, half):
        """``picture``: the whole frame, drawn large. The crown is the highest thing within ``half`` of ``x``: a raised hand or a tail is not it."""
        k = picture.width / frame[0]; strip = picture.getchannel("A").crop((round((x - half) * k), 0, round((x + half) * k), round(chin * k))); box = strip.point(lambda a: 255 if a > 100 else 0).getbbox()
        if box is None: raise ValueError("there is no head where the portrait looks for one")
        return cls(tuple(frame), x, box[1] / k, chin)

    @property
    def head(self): return self.chin - self.crown

    def room(self, width):
        """The box of the frame that ``portrait`` and ``face`` read."""
        high = width * 1.25; face = self.head * (1 + UNDER_CHIN) / (1 - FACE_ROOM); top = self.crown - face * FACE_ROOM; half = max(width, face * FACE_SIZE[0] / FACE_SIZE[1]) / 2
        return self.x - half, min(top, self.crown - high * HEADROOM), self.x + half, max(top + face, self.crown + high * (1 - HEADROOM))

    def portrait(self, picture, width):
        """Head and shoulders, ``width`` wide."""
        high = width * 1.25; guide = FaceGuide(self.x, self.crown, width, high, *map(float, self.frame))
        return render_framed_portrait(picture, guide, view_width=width, center_y=self.crown + high * (.5 - HEADROOM))

    def face(self, picture):
        """The face alone, as large as it goes."""
        k = picture.width / self.frame[0]; high = self.head * (1 + UNDER_CHIN) / (1 - FACE_ROOM); top = self.crown - high * FACE_ROOM; wide = high * FACE_SIZE[0] / FACE_SIZE[1]
        return picture.crop(tuple(round(n * k) for n in (self.x - wide / 2, top, self.x + wide / 2, top + high))).resize(FACE_SIZE, Image.Resampling.LANCZOS)
