"""Neutral underwater and coastal source cards, independent of dimension."""
from __future__ import annotations

from .aquatic_landscape import (
    WaterLight, Substrate, PlantStyle, CoralStyle, water_column, littoral_sky,
    bank_profile, reef_shelves, meadow, coral_bank, estuary_flats, reed_bank,
    tidepools,
)

SHALLOW=WaterLight(((0.,(145,215,210)),(.24,(94,180,178)),(.47,(49,139,152)),
                    (.72,(31,100,126)),(1.,(24,70,100))),
                   (156,218,197),.33,.19,180,.87)
TURBID=WaterLight(((0.,(161,186,148)),(.28,(117,157,127)),(.47,(80,125,109)),
                   (.73,(53,88,87)),(1.,(33,59,68))),
                  (177,193,137),.20,.075,410,.62)
DEEP=WaterLight(((0.,(24,55,84)),(.32,(19,40,65)),(.60,(13,27,49)),
                 (1.,(8,17,33))), (67,105,135),0.,0.,65,.38)
DISTANT=Substrate((51,109,126),(82,142,148),(35,83,105),
                  (38,86,109),(96,144,146),(48,107,132),(105,169,172))
ABYSS=Substrate((29,52,73),(47,77,96),(17,34,53),
                (20,39,58),(55,76,93),(20,40,64),(54,77,100))
REEF=Substrate((43,87,95),(85,123,122),(24,57,74),
               (36,73,87),(100,137,123),(43,107,125),(116,168,164))
SAND=Substrate((86,123,119),(128,153,139),(43,83,92),
               (68,107,112),(147,162,142),(57,118,139),(143,185,180))
FRESH=Substrate((75,106,84),(119,139,97),(46,76,68),
                (53,81,70),(135,145,105),(62,103,99),(127,161,134))
COAST=Substrate((100,119,112),(147,151,130),(64,87,89),
                (86,107,103),(150,160,137),(82,144,150),(159,194,183))
MARSH=Substrate((117,132,100),(162,165,122),(69,96,86),
                (101,118,94),(157,161,122),(85,138,142),(159,190,171))
KELP=PlantStyle((46,93,75),(102,145,98),(54,100,76),(132,145,86))
FAR_KELP=PlantStyle((62,117,110),(85,140,128),(56,108,107),(95,147,127))
GRASS=PlantStyle((67,111,82),(117,150,101),(53,95,75),(126,147,94))
POND=PlantStyle((63,104,63),(131,157,90),(53,88,57),(126,153,83))
REEDS=PlantStyle((91,121,71),(153,166,96),(91,105,68),(132,109,66))
CORAL=(CoralStyle((143,108,111),(192,153,143),(84,77,92),(181,144,136)),
       CoralStyle((138,122,88),(190,165,114),(93,88,79),(176,153,105)),
       CoralStyle((107,114,140),(154,153,173),(68,79,103),(145,142,163)))


def aquatic_shallow_light(art):
    return water_column(art,SHALLOW)


def aquatic_green_water(art):
    return water_column(art,TURBID)


def aquatic_abyssal_blue(art):
    return water_column(art,DEEP)


def aquatic_tidal_day(art):
    return littoral_sky(art,((0.,(91,151,184)),(.34,(156,193,201)),
                              (.529,(211,218,198)),(.53,(111,164,169)),
                              (.76,(73,135,149)),(1.,(46,96,125))),
                        (220,226,210),(166,203,198))


def aquatic_reef_escarpments(art):
    edge=bank_profile(.65,.028,.72)
    return reef_shelves(art,DISTANT,edge=edge,rocks=(
        (.13,.68,.16,.145),(.27,.66,.22,.235),(.46,.69,.13,.096),
        (.61,.66,.19,.19),(.79,.68,.24,.21),(.90,.69,.09,.088)))


def aquatic_submerged_canyon(art):
    # Two sedimentary shoulders frame a central open trench. The two ends
    # have the same edge elevation and quiet horizontal margins.
    edge=[(0,.53),(.06,.53),(.11,.52),(.15,.46),(.24,.45),(.30,.48),
          (.33,.55),(.37,.57),(.40,.65),(.45,.70),(.55,.70),(.61,.65),
          (.64,.56),(.70,.54),(.74,.47),(.84,.47),(.90,.50),(.95,.53),(1,.53)]
    return reef_shelves(art,ABYSS,edge=edge,rocks=(
        (.25,.51,.13,.10),(.32,.59,.10,.077),(.42,.70,.10,.045),
        (.59,.70,.12,.064),(.72,.56,.12,.11),(.83,.51,.14,.10)))


def aquatic_distant_kelp(art):
    return meadow(art,DISTANT,FAR_KELP,form='ribbon',base=.68,clusters=(
        (.19,.16,5,.21),(.45,.15,6,.28),(.77,.18,7,.23)))


def aquatic_estuary_flats(art):
    return estuary_flats(art,MARSH,base=.555,channels=4)


def aquatic_plate_reef(art):
    return coral_bank(art,REEF,CORAL,rocks=(
        (.15,.705,.17,.085),(.31,.70,.18,.135),(.50,.71,.16,.072),
        (.70,.70,.23,.143),(.87,.71,.14,.083)),colonies=(
        (.12,.086,'plate'),(.22,.066,'massive'),(.31,.105,'plate'),
        (.43,.065,'massive'),(.51,.09,'plate'),(.64,.06,'massive'),
        (.72,.105,'plate'),(.86,.078,'plate')))


def aquatic_seagrass_meadow(art):
    return meadow(art,SAND,GRASS,form='grass',base=.635,clusters=(
        (.14,.13,9,.12),(.34,.17,11,.15),(.63,.20,13,.17),(.86,.13,9,.12)))


def aquatic_ribbon_kelp(art):
    return meadow(art,REEF,KELP,form='ribbon',base=.68,clusters=(
        (.18,.10,4,.245),(.43,.085,3,.19),(.71,.15,5,.28),(.87,.055,2,.20)))


def aquatic_pondweed_beds(art):
    return meadow(art,FRESH,POND,form='pondweed',base=.65,clusters=(
        (.15,.13,6,.19),(.37,.18,8,.23),(.68,.17,7,.18),(.87,.085,4,.21)))


def aquatic_tidepool_rocks(art):
    return tidepools(art,COAST,pools=(
        (.22,.643,.095,.028),(.47,.649,.101,.032),(.76,.646,.085,.029),
        (.57,.724,.064,.027)))


def aquatic_estuary_reeds(art):
    return reed_bank(art,MARSH,REEDS,clusters=(
        (.14,.12,6,.14),(.36,.16,8,.19),(.64,.15,8,.17),(.87,.13,6,.14)))
