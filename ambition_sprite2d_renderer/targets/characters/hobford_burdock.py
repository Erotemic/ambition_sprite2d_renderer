"""Burdock, the mayor's brother, wears a straw hat on the same badger rig."""
from ._woodland_carnivores import BadgerArt, BADGER, wildlife_metadata
from ._heavy_quadruped import shape, line


class FarmerArt(BadgerArt):
    def paint_head(self, c, B, p, yaw):
        super().paint_head(c, B, p, yaw)
        # The hat is on the head's own axes, as his brother's is.
        shape(c, B([(-17,-23),(-16,-37),(-10,-42),(4,-42),(9,-37),(10,-23)],
                   [(-16,-25),(-14,-39),(-8,-44),(8,-44),(14,-39),(16,-25)]), '#d9b45c', '#6b4d22', 1.5)
        shape(c, B([(-15,-36),(-10,-40),(-8,-27),(-14,-26)],
                   [(-12,-38),(-7,-42),(-6,-28),(-12,-27)]), '#f0d58c')
        shape(c, B([(-17,-29),(10,-29),(10,-23),(-17,-23)],
                   [(-16,-31),(16,-31),(16,-25),(-16,-25)]), '#a1453a')
        shape(c, B([(-37,-22),(-19,-25),(11,-25),(30,-24),(33,-20),(10,-19),(-19,-18),(-38,-17)],
                   [(-35,-24),(-16,-27),(16,-27),(35,-24),(35,-19),(15,-21),(-15,-21),(-35,-19)]),
              '#d9b45c', '#6b4d22', 1.4)
        line(c, B([(-32,-21),(-14,-22),(8,-22),(27,-22)],
                  [(-30,-23),(-12,-24),(12,-24),(30,-23)]), '#f0d58c', 1.)
        # One straw is always loose.
        line(c, B([(24,-22),(33,-29)], [(24,-24),(32,-32)]), '#f0d58c', 1.4)


TARGET_NAME = 'hobford_burdock'
ART = FarmerArt(TARGET_NAME, BADGER, wildlife_metadata(
    'npc_hobford_burdock', 'Burdock', ['mustelid', 'badger'],
    'A Eurasian badger in a wide straw hat with a red band.', ('dig', 'forage')))
ACTOR_METADATA = ART.ACTOR_METADATA
FRAME_SIZE = ART.FRAME_SIZE
ROWS = ART.ROWS
render = ART.render
_render_frame = ART.render_frame
TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA}}
