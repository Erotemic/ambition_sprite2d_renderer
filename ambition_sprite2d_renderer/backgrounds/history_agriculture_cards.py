"""Mixable agrarian cards; named regional recipes bind these palettes and forms.

The painting API in agrarian_landscape deliberately takes material palettes
and morphology independently. New regions can reuse existing card IDs or
bind new combinations without copying the geometry. No unique monuments or
interactive equipment are part of these cards.
"""
from . import agrarian_landscape as ag
from .history_origins import MEGALITH, INDUS, YELLOW_RIVER, MAIZE
from .history_eras import CRESCENT, NILE

DOWNS = ag.LandPalette((142,125,83),MEGALITH['downs'],MEGALITH['chalk'],(99,139,150),MEGALITH['low'])
DRY = ag.LandPalette(CRESCENT['mud'],(155,157,91),CRESCENT['mud_dark'],CRESCENT['river'],CRESCENT['low'])
RIVER = ag.LandPalette(NILE['sand'],(115,147,74),(199,151,97),NILE['nile'],NILE['low'])
LOESS = ag.LandPalette(YELLOW_RIVER['loess_dark'],(136,150,83),YELLOW_RIVER['loess'],YELLOW_RIVER['river'],YELLOW_RIVER['low'])
UPLAND = ag.LandPalette(MAIZE['terrace'],MAIZE['terrace_green'],(153,131,116),(102,148,164),MAIZE['low'])

THATCH = ag.BuildingPalette((179,161,117),MEGALITH['thatch'],(92,70,45),(76,65,45))
ADOBE = ag.BuildingPalette(CRESCENT['mud'],(160,112,71),(114,75,48),(87,59,42))
BRICK = ag.BuildingPalette(INDUS['brick'],INDUS['brick_light'],(143,81,48),(81,45,34))
EARTH = ag.BuildingPalette((191,156,105),(140,112,66),(104,76,47),(83,61,42))
WHEAT = ag.Crop((161,148,77),CRESCENT['wheat'],.092,'wheat')
MILLET = ag.Crop((113,145,64),YELLOW_RIVER['millet'],.079,'millet')
CORN = ag.Crop(MAIZE['maize'],MAIZE['tassel'],.127,'maize')


def history_farm_clouded_sky(art):
    return ag.sky(art,MEGALITH['top'],MEGALITH['mid'],MEGALITH['low'],DOWNS.green,
                  MEGALITH['cloud'],MEGALITH['cloud_shadow'],coverage=.56)


def history_farm_warm_sky(art):
    return ag.sky(art,CRESCENT['top'],CRESCENT['mid'],CRESCENT['low'],DRY.earth,
                  (244,208,168),(163,132,155),coverage=.47)


def history_farm_highland_sky(art):
    return ag.sky(art,MAIZE['top'],MAIZE['mid'],MAIZE['low'],UPLAND.green,
                  (245,237,224),(159,181,205),coverage=.48)


def history_farm_chalk_downs(art):
    return ag.cultivated_terrain(art,DOWNS,relief=.065,chalk=True)


def history_farm_irrigation_plain(art):
    return ag.river_plain(art,DRY,narrow=True)


def history_farm_river_floodplain(art):
    return ag.river_plain(art,RIVER)


def history_farm_loess_banks(art):
    return ag.cut_bank(art,LOESS)


def history_farm_upland_terraces(art):
    return ag.cultivated_terrain(art,UPLAND,relief=.105,terraces=True)


def history_farm_longhouses(art):
    return ag.settlement(art,DOWNS,THATCH,form='longhouse')


def history_farm_adobe_village(art):
    return ag.settlement(art,DRY,ADOBE,form='adobe')


def history_farm_brick_quarters(art):
    return ag.settlement(art,DRY,BRICK,form='brick')


def history_farm_earthen_courts(art):
    return ag.settlement(art,LOESS,EARTH,form='rammed_earth')


def history_farm_wheat_rows(art):
    return ag.crop_field(art,DRY,WHEAT)


def history_farm_millet_rows(art):
    return ag.crop_field(art,LOESS,MILLET)


def history_farm_maize_rows(art):
    return ag.crop_field(art,UPLAND,CORN)


def history_farm_date_groves(art):
    return ag.palm_grove(art,RIVER,(146,105,63),(74,114,70))
