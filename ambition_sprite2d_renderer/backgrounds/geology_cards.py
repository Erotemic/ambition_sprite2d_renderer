"""Neutral natural scenery card bindings; no specific era or dimension."""
from __future__ import annotations

from dataclasses import replace
from ._scenery_canvas import SceneryCanvas
from .geologic_landscape import (
    RockStyle, WetlandStyle, atmosphere, stratified_face, shield_slopes,
    basalt_bank, flooded_lowlands, marsh, mineral_terraces, sediment_shelves,
)

BASALT = RockStyle((76,88,90),(112,123,119),(48,59,65),
                   ((82,92,94),(70,81,87),(64,76,80)),(78,93,83))
DISTANT_BASALT = RockStyle((115,129,126),(144,154,143),(84,99,100),
                          ((121,134,129),(101,116,115)),(104,125,111))
SANDSTONE = RockStyle((163,132,97),(202,169,123),(107,88,77),
                     ((174,145,110),(155,123,94),(186,152,114),(150,118,92)),(157,135,95))
REDSTONE = RockStyle((159,107,76),(202,143,91),(108,73,67),
                    ((180,125,86),(165,108,77),(191,139,97),(152,100,75)),(167,118,78))
SHALE = RockStyle((123,130,109),(166,158,127),(82,94,85),
                 ((132,138,118),(123,129,110),(146,147,123),(112,124,107)),(112,129,90))
SHIELD = RockStyle((117,123,111),(154,143,114),(87,99,96),
                  ((120,128,111),),(118,130,105))
SINTER = RockStyle((178,144,109),(218,190,145),(121,103,88),
                  ((184,155,117),),(160,137,104))
MARSH = WetlandStyle((83,127,118),(148,173,140),(100,126,75),
                     (85,100,70),(112,119,75),(90,130,74))
SWAMP = WetlandStyle((58,99,91),(105,144,122),(77,104,69),
                     (65,83,65),(105,107,72),(69,112,68))
FLOODPLAIN = WetlandStyle((134,165,157),(184,193,166),(122,151,115),
                          (111,130,101),(133,144,101),(118,151,106))


def terrain_humid_haze(art):
    return atmosphere(art,[(0,(54,103,115)),(.27,(103,152,153)),
                           (.51,(192,209,177)),(.64,(181,203,172)),
                           (1,(111,157,137))],(216,223,188),density=.42)


def terrain_volcanic_haze(art):
    return atmosphere(art,[(0,(71,79,101)),(.30,(144,139,140)),
                           (.53,(221,175,122)),(.66,(232,191,136)),
                           (1,(153,136,111))],(228,194,155),density=.46,stretch=4.)


def terrain_shield_ridges(art):
    c=SceneryCanvas(art)
    shield_slopes(c,art.rand('shield range'),SHIELD,[(.28,.425,.255),(.66,.37,.31)],floor=.64)
    return c.layer()


def terrain_sedimentary_escarpments(art):
    c=SceneryCanvas(art)
    outline=[(0,.62),(.065,.62),(.10,.50),(.145,.46),(.18,.40),(.26,.385),
             (.31,.405),(.33,.48),(.37,.49),(.40,.59),(.47,.60),(.51,.51),
             (.54,.46),(.62,.435),(.65,.45),(.71,.42),(.76,.44),(.79,.50),
             (.85,.53),(.90,.61),(.955,.62),(1,.62)]
    stratified_face(c,art.rand('escarpments'),outline,SHALE,levels=(.43,.47,.51,.58,.65,.74),erosion=.88)
    return c.layer()


def terrain_basalt_cliffs(art):
    return basalt_bank(art,DISTANT_BASALT,groups=((.22,9,.22),(.55,8,.32),(.80,6,.18)),width=.027,floor=.65)


def terrain_flooded_lowlands(art):
    return flooded_lowlands(art,FLOODPLAIN,base=.54,pools=4)


def terrain_sandstone_mesas(art):
    c=SceneryCanvas(art)
    profile=[(0,.64),(.055,.64),(.10,.59),(.16,.57),(.19,.47),(.22,.43),
             (.31,.43),(.35,.45),(.36,.54),(.41,.56),(.45,.63),(.51,.63),
             (.56,.58),(.59,.49),(.63,.47),(.66,.38),(.75,.38),(.78,.42),
             (.79,.49),(.82,.51),(.86,.59),(.92,.63),(.965,.64),(1,.64)]
    stratified_face(c,art.rand('sandstone mesas'),profile,REDSTONE,levels=(.42,.46,.51,.55,.595,.66,.74),erosion=.58)
    return c.layer()


def terrain_horsetail_marsh(art):
    return marsh(art,MARSH,clusters=((.13,.10,.19),(.36,.115,.235),(.66,.125,.25),(.87,.085,.18)))


def terrain_scale_tree_swamp(art):
    return marsh(art,SWAMP,clusters=((.19,.115,.24),(.44,.10,.285),(.73,.125,.26),(.89,.062,.18)),trees=True)


def terrain_broken_basalt(art):
    return basalt_bank(art,BASALT,groups=((.20,5,.17),(.48,6,.25),(.78,5,.20)),width=.037,floor=.68,talus=True)


def terrain_travertine_pools(art):
    return mineral_terraces(art,SINTER,(97,156,151),count=4)


def terrain_sediment_shelves(art):
    return sediment_shelves(art,SHALE)


def terrain_redstone_shelves(art):
    # Same exposed-bed geometry, separate warm lithology binding.
    warm=replace(REDSTONE,surface=(157,121,87))
    return sediment_shelves(art,warm,phase=2.8)
