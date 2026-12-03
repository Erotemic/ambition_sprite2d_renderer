"""Published architectural materials, not dimension-specific locations."""
from functools import partial

from .architectural_landscape import Masonry, arcade, colonnade, fortifications, market_street, rooftop_district

LIMESTONE = Masonry((186,177,151),(218,208,180),(145,139,129),(149,145,133),
                    (94,103,108),(161,104,78),(115,86,68),(167,118,83))
IVORY = Masonry((190,194,185),(223,225,210),(143,157,163),(157,168,168),
                (95,122,145),(86,125,168),(118,135,147),(185,152,103))
SLATE = Masonry((155,153,143),(192,189,173),(111,122,122),(120,127,125),
                (77,94,105),(88,108,125),(99,76,60),(139,112,80))
TERRACOTTA = Masonry((182,149,121),(219,188,150),(138,112,101),(151,122,105),
                     (90,96,96),(157,92,69),(117,83,67),(113,146,141))
TIMBER = Masonry((193,181,153),(222,208,172),(137,134,111),(151,143,125),
                 (85,91,89),(119,103,83),(111,88,66),(126,145,121))

# A single binding can serve any biome with compatible scale and lighting.
architecture_terracotta_quarters = partial(rooftop_district,p=LIMESTONE,forms=('hip','flat','gable'))
architecture_slate_quarters = partial(rooftop_district,p=SLATE,forms=('gable','hip'),timber_frame=True)
architecture_ivory_quarters = partial(rooftop_district,p=IVORY,forms=('dome','gable','flat','hip'))
architecture_limestone_arcade = partial(arcade,p=LIMESTONE,style='round',bays=5)
architecture_ivory_colonnade = partial(colonnade,p=IVORY,bays=6)
architecture_brick_aqueduct = partial(arcade,p=TERRACOTTA,bays=6,aqueduct=True)
architecture_stone_aqueduct = partial(arcade,p=SLATE,bays=5,aqueduct=True)
architecture_pointed_cloister = partial(arcade,p=SLATE,style='pointed',bays=5)
architecture_rubble_fortifications = partial(fortifications,p=SLATE,rubble=True)
architecture_timber_palisade = partial(fortifications,p=TIMBER,timber=True)
architecture_timber_market = partial(market_street,p=TIMBER,timber_frame=True,roofs=('gable','hip'))
architecture_stucco_market = partial(market_street,p=TERRACOTTA,timber_frame=False,roofs=('flat','hip','dome'))
