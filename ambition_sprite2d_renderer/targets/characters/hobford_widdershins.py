"""Mayor Widdershins wears a top hat on the existing badger rig."""
import math
from dataclasses import replace

from ...authoring.rig import frame_phase, smooth_track
from ._heavy_quadruped import shape, line
from ._small_mammals import MammalPose, rows
from ._woodland_carnivores import BadgerArt, BADGER, wildlife_metadata


class MayorArt(BadgerArt):
    BASE_ROWS, MIRROR_OF, ROWS, TWEENS = rows([
        ('dig', 20, 55), ('forage', 16, 85), ('sleep_start', 6, 110), ('sleep', 8, 130), ('wake', 6, 100)])
    #: Curled down on a bed: his belly on it, his legs folded, his chin low.
    ASLEEP = MammalPose(bob=15., tilt=3., fold=.62, nod=13., tail=18., ear=-6., eye='shut')

    def pose(self, row, i, n):
        if row not in ('sleep_start', 'sleep', 'wake'):
            return super().pose(row, i, n)
        a = self.ASLEEP
        if row == 'sleep':
            breath = math.sin(math.tau * frame_phase(i, n, True))
            return replace(a, bob=a.bob - .7 * breath, nod=a.nod - .8 * breath)
        t = frame_phase(i, n, False)
        k = smooth_track(t, [(0, 0), (.85, 1), (1, 1)] if row == 'sleep_start' else [(0, 1), (.15, 1), (1, 0)])
        return MammalPose(bob=a.bob * k, tilt=a.tilt * k, fold=a.fold * k, nod=a.nod * k, tail=a.tail * k,
                          ear=a.ear * k, eye='shut' if k > .55 else 'open')

    def paint_head(self, c, B, p, yaw):
        super().paint_head(c, B, p, yaw)
        # The head-local hat follows nods, hits and every turn. The body box
        # remains that of the badger, not the accessory.
        crown = B([(-18,-23),(-20,-51),(-16,-55),(8,-55),(12,-51),(10,-23)],
                  [(-16,-25),(-18,-53),(-14,-57),(14,-57),(18,-53),(16,-25)])
        shape(c, crown, '#333039', '#24212a', 1.5)
        shape(c, B([(-16,-50),(-12,-52),(-10,-28),(-15,-27)],
                   [(-14,-52),(-9,-54),(-9,-29),(-13,-28)]), '#66616b')
        shape(c, B([(-18,-30),(10,-30),(10,-23),(-18,-23)],
                   [(-16,-32),(16,-32),(16,-25),(-16,-25)]), '#805342')
        shape(c, B([(-29,-26),(-17,-24),(10,-24),(23,-27),(24,-23),(9,-20),(-19,-20),(-30,-22)],
                   [(-28,-28),(-15,-26),(15,-26),(28,-28),(29,-24),(15,-22),(-15,-22),(-29,-24)]),
              '#333039', '#24212a', 1.4)
        line(c, B([(-25,-24),(-12,-22),(7,-22),(19,-24)],
                  [(-25,-26),(-12,-24),(12,-24),(25,-26)]), '#6a6570', 1.)


TARGET_NAME = 'hobford_widdershins'
ART = MayorArt(TARGET_NAME, BADGER, wildlife_metadata(
    'npc_hobford_widdershins', 'Mayor Widdershins', ['mustelid', 'badger'],
    'A Eurasian badger in a charcoal top hat with a brown hatband.', ('dig', 'forage')))
ACTOR_METADATA = ART.ACTOR_METADATA
FRAME_SIZE = ART.FRAME_SIZE
ROWS = ART.ROWS
render = ART.render
_render_frame = ART.render_frame
TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA}}
