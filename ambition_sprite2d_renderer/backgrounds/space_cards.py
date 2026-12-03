"""Dimension-neutral publication bindings for astronomical scenery."""
from .astronomical_landscape import (
    SpaceStyle, PlanetStyle, SurfaceStyle, StationStyle, starfield,
    planet_body, planet_horizon, airless_landscape, solar_trusses,
    station_spar, pressure_deck, service_trusses, observation_ports,
)

SPACE=SpaceStyle((12,16,32),(7,10,22),(209,220,239),(93,76,145),(176,112,148))
GAS=PlanetStyle((179,143,111),(234,201,149),(25,25,39),(123,98,111),(181,163,144),(205,182,155))
MOON=PlanetStyle((99,113,128),(190,196,196),(22,27,40),(118,133,143),(155,166,184),(193,205,217))
WORLD=PlanetStyle((29,75,126),(172,143,94),(12,21,40),(88,120,89),(171,196,220),(151,195,233))
REGOLITH=SurfaceStyle((86,91,107),(146,150,161),(48,54,72),(116,121,133),(128,141,158))
ICE=SurfaceStyle((81,119,143),(154,191,207),(38,64,89),(113,150,176),(180,214,224))
STATION=StationStyle((94,112,132),(153,177,194),(37,48,66),(60,76,98),(38,65,105),(75,116,163),(126,197,207),(199,151,83))


def space_starfield(art):
    return starfield(art,SPACE)


def space_nebula(art):
    return starfield(art,SPACE,nebula=.96,count=770)


def space_ringed_giant(art):
    return planet_body(art,GAS,center=(.53,.433),radius=.105,rings=True)


def space_ringed_giant_sky(art):
    return art.over(starfield(art,SPACE),
                    planet_body(art,GAS,center=(.65,.385),radius=.095,rings=True))


def space_rocky_moon(art):
    return planet_body(art,MOON,center=(.69,.432),radius=.084,gas=False)


def space_planet_horizon(art):
    return planet_horizon(art,WORLD,SPACE)


def space_airless_ridges(art):
    return airless_landscape(art,REGOLITH)


def space_ice_ridges(art):
    return airless_landscape(art,ICE,icy=True)


def space_regolith_shelves(art):
    return airless_landscape(art,REGOLITH,near=True,craters=8)


def space_ice_fractures(art):
    return airless_landscape(art,ICE,near=True,icy=True)


def space_distant_station(art):
    return station_spar(art,STATION)


def space_solar_trusses(art):
    return solar_trusses(art,STATION)


def space_pressure_modules(art):
    return pressure_deck(art,STATION,grounded=True)


def space_service_trusses(art):
    return service_trusses(art,STATION)


def space_observation_ports(art):
    return observation_ports(art,STATION,bays=3)
