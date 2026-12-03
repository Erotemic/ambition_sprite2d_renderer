"""Dimension-neutral bindings for subterranean scenery primitives."""
from .subterranean_landscape import (
    CavernStyle, RootStyle, MineralStyle, RiverStyle, wall, solution_arches,
    rooted_ceiling, river_channel, riverbank, lava_tube, lava_shelves,
    mineral_ledge, geode_faces, flowstone_banks,
)

EARTH = CavernStyle((80,64,48),(129,105,70),(39,34,31),(65,55,45),(103,83,61))
LIMESTONE = CavernStyle((76,88,88),(132,145,133),(30,44,52),(53,72,79),(103,117,111))
CALCITE = CavernStyle((101,106,95),(166,161,131),(46,53,55),(64,82,84),(125,130,112))
BASALT = CavernStyle((63,57,65),(112,90,85),(30,27,38),(52,42,46),(86,70,71))
ORE_ROCK = CavernStyle((79,74,82),(122,111,111),(37,35,48),(59,60,72),(99,92,100))
ROOTS = RootStyle((117,88,53),(156,126,77),(56,43,32))
WATER = RiverStyle((36,78,88),(78,126,128),(135,170,153))
COPPER = MineralStyle((103,77,59),(150,115,75),(69,53,49),(175,142,101))
AMETHYST = MineralStyle((122,101,139),(148,126,177),(70,53,95),(198,177,211))


def subterranean_earth_wall(art):
    return wall(art,EARTH,roof=.31,floor=.71,relief=.069)


def subterranean_deep_wall(art):
    return wall(art,LIMESTONE,roof=.28,floor=.73,relief=.085)


def subterranean_thermal_wall(art):
    return wall(art,BASALT,roof=.30,floor=.72,relief=.061,warm=True)


def subterranean_solution_arches(art):
    return solution_arches(art,LIMESTONE,spans=((.22,.163),(.56,.145),(.85,.088)))


def subterranean_river_channel(art):
    return river_channel(art,LIMESTONE,WATER,shore=.49)


def subterranean_lava_tube(art):
    return lava_tube(art,BASALT,roof=.335,floor=.685)


def subterranean_root_canopy(art):
    return rooted_ceiling(art,EARTH,ROOTS,sites=((.13,.19,.015,.042),(.29,.25,.021,-.038),
        (.45,.13,.011,.049),(.63,.23,.018,.036),(.83,.19,.016,-.046)),level=.322)


def subterranean_riverbank(art):
    return riverbank(art,CALCITE,level=.64,sites=7)


def subterranean_lava_shelves(art):
    return lava_shelves(art,BASALT,level=.60)


def subterranean_ore_seams(art):
    return mineral_ledge(art,ORE_ROCK,COPPER,sites=((.17,.10),(.43,.085),(.71,.10),(.87,.055)),level=.565)


def subterranean_geode_faces(art):
    return geode_faces(art,ORE_ROCK,AMETHYST,sites=((.18,.062,.045),(.43,.100,.055),(.73,.077,.058),(.88,.041,.034)),level=.50)


def subterranean_flowstone_banks(art):
    return flowstone_banks(art,CALCITE,groups=((.16,.10,.105),(.42,.13,.14),(.70,.15,.12),(.89,.07,.085)))
