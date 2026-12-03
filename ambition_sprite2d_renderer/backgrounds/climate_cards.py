"""Dimension-neutral weather, snow, and arid landscape publication presets."""
from .climatic_landscape import (CloudStyle, SnowStyle, DuneStyle, cloud_deck, sea_surface,
    suspended_haze, snowy_massifs, snowy_woodland, snowdrift_banks, dune_sea, dry_scrub)

STORM=CloudStyle(((0.,(43,61,86)),(.38,(83,102,123)),(.58,(160,175,177)),
    (.73,(185,195,183)),(1.,(118,143,153))), (54,70,92),(89,108,129),(150,168,179),(191,200,190))
RAIN=CloudStyle(((0.,(94,119,138)),(.38,(144,164,174)),(.62,(187,199,194)),
    (1.,(149,168,170))), (108,130,143),(151,169,177),(205,215,215),(212,219,208))
WINTER=CloudStyle(((0.,(133,156,180)),(.36,(178,197,209)),(.64,(222,229,230)),
    (1.,(187,205,216))), (155,178,194),(187,204,216),(231,237,239),(235,239,237))
DUST=CloudStyle(((0.,(136,126,119)),(.36,(181,155,127)),(.61,(226,184,134)),
    (1.,(206,159,108))), (161,130,109),(194,160,125),(231,197,148),(246,212,163))
ALPINE=SnowStyle((110,137,154),(79,108,132),(227,238,239),(173,197,213),(91,129,135))
BOREAL=SnowStyle((113,133,143),(86,109,126),(205,225,231),(153,183,198),(100,139,145))
WINTER_NEAR=SnowStyle((96,116,127),(72,91,110),(222,234,235),(159,188,204),(66,107,115))
ARID=DuneStyle((194,157,119),(207,164,113),(184,138,93),(132,105,83),(113,114,79))


def climate_storm_front(art):
    return cloud_deck(art,STORM,base=.435,thickness=.21,turbulence=.13,storm=True,distant_rain=.35)


def climate_storm_sea(art):
    sky=cloud_deck(art,STORM,base=.435,thickness=.21,turbulence=.13,storm=True,distant_rain=.35)
    return sea_surface(art,sky)


def climate_rain_overcast(art):
    return cloud_deck(art,RAIN,base=.455,thickness=.23,turbulence=.055,distant_rain=.29)


def climate_winter_overcast(art):
    return cloud_deck(art,WINTER,base=.41,thickness=.19,turbulence=.035,density=.65)


def climate_dust_sky(art):
    return cloud_deck(art,DUST,base=.49,thickness=.23,turbulence=.042,density=.46)


def climate_alpine_massifs(art):
    crests=(
        ((.045,.61),(.11,.52),(.17,.39),(.21,.43),(.27,.32),(.30,.36),(.34,.35),(.41,.52),(.48,.62)),
        ((.32,.61),(.38,.49),(.43,.425),(.49,.325),(.52,.32),(.55,.305),(.60,.35),(.64,.36),(.70,.49),(.76,.64)),
        ((.65,.63),(.70,.52),(.77,.40),(.82,.345),(.86,.40),(.89,.43),(.94,.55),(.955,.62)),
    )
    return snowy_massifs(art,ALPINE,crests=crests,base=.64)


def climate_snowy_ridges(art):
    return snowy_woodland(art,BOREAL,count=33,height=(.085,.175),ground=.60,distant=True)


def climate_dune_sea(art):
    return dune_sea(art,ARID,layers=4,base=.54,relief=.085)


def climate_snow_firs(art):
    return snowy_woodland(art,WINTER_NEAR,count=13,height=(.18,.33),ground=.655,snow_cover=.9)


def climate_snowdrift_banks(art):
    return snowdrift_banks(art,WINTER_NEAR,base=.61,rocks=11)


def climate_dry_scrub(art):
    return dry_scrub(art,ARID,base=.61,clusters=15)


def climate_valley_mist(art):
    return suspended_haze(art,(192,213,213),bands=((.565,.075,.33),(.635,.11,.39)),drift=.031)


def climate_sea_fog(art):
    return suspended_haze(art,(194,208,213),bands=((.49,.095,.23),(.585,.13,.44),(.69,.15,.25)),drift=.016,stretch=6.)


def climate_windblown_dust(art):
    return suspended_haze(art,(223,184,129),bands=((.55,.085,.20),(.635,.12,.45)),drift=.036,stretch=7.)
