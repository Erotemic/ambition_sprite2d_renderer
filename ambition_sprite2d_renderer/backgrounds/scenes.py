"""The parallax scenes: what is behind the play in each biome.

A scene has four layers, from the far one to the near one: `sky`,
`far_backplate`, `near_background` and `foreground_atmosphere`. The game
draws each one as a square panel larger than the view, and moves the near
ones more than the far ones when the camera moves.

What the view shows of a panel
------------------------------

A 16:9 view shows only the middle band of a square panel: about `v` 0.27 to
0.73 of the sky, and about 0.32 to 0.68 of the near layer when the camera is
at the middle of the room (0.18 to 0.82 over the full height of a room). A
thing above or below that band is seen only in a taller view. So a scene has
its horizon near `HORIZON`, its sun or moon above it in the band, and plain
ground below.

How a scene stays behind the play
---------------------------------

- A far thing has the colour of the air: each layer is mixed with the sky
  colour of the scene, the far one most.
- No layer has the lightest or the darkest values of the scene's play art in
  a large area, and no layer has small parts with hard contrast.
- The near layer is the darkest one, with a thin light on the edges that
  face the light of the scene.

The art is made here, with `artkit`, and published as PNG files. The game
draws no part of it.
"""

from __future__ import annotations
import math

from . import history_agriculture_cards

from . import art_quarter_cards
from typing import Callable

from . import noodly_cards

from . import science_cards

import numpy as np
from PIL import Image
from . import neural_cards

from . import art_cards, boss_backstage
from . import arenas, art_dimension, authority, automaton, boss_stage, business, neural, springtime, unfinished, art_quarters, eureka, evil, foregrounds, frontier, frontier_slice, hobford, history_americas_pacific, history_atlantic, history_bengal, history_brazil, history_central_africa, history_east_asia_coast, history_eras, history_japan, history_oceania, history_origins, history_south_america, history_southeast_asia, interiors, math_town, military_tower, ninja_village, noodly, orbital, outdoors, pirate_port, room_look_sky
from . import magical_cards
from . import starter
from . import geology_cards
from . import abstract_cards
from . import interior_cards
from . import history_budj_bim
from . import climate_cards
from . import barrow_vault, elemental_mine, forest_grove, history_micronesia, mountain_pass, void_regions
from . import fascist_cards
from . import aquatic_cards
from . import space_cards
from . import cove_coast, water_reef
from . import voyage_cards
from . import automaton_cards
from . import botanical_cards
from . import business_cards
from . import architecture_cards
from .artkit import Art
from . import western_cards
from .parts import LAYER_BLUR, LAYER_SIZE
from .artkit import SUPERSAMPLE
from ..authoring.texel_density import panel_side
from . import fantasy_cards
from . import industry_cards
from . import subterranean_cards
from . import basement_foundry, hub_city, undertown
from . import math_cards
from . import layering_exhibit
from . import hotel_depth, first_morning

from . import pvn_cards

from . import authority_cards

from . import history_landscape_cards

# ---------------------------------------------------------------------------
# The table of scenes
# ---------------------------------------------------------------------------

Scene = Callable[[str, Art], np.ndarray]

SCENES: dict[str, Scene] = {
    "hub": arenas.hub,
    "lab": interiors.lab,
    "alarm": interiors.alarm,
    "undertown": interiors.undertown,
    "basement": interiors.foundry,
    "cave": interiors.cave,
    "cove": outdoors.cove,
    "water": outdoors.water,
    "forest": outdoors.forest,
    "primeval": outdoors.primeval,
    "starlight": outdoors.starlight,
    "stardune": outdoors.stardune,
    "starless": outdoors.starless,
    "void_castle": outdoors.void_castle,
    "void": outdoors.void,
    "void_rift": void_regions.void_rift,
    "void_gallery": void_regions.void_gallery,
    "void_falls": void_regions.void_falls,
    "void_heart": void_regions.void_heart,
    "void_nursery": void_regions.void_nursery,
    "void_ledges": void_regions.void_ledges,
    "void_coliseum": void_regions.void_coliseum,
    "void_wastes": void_regions.void_wastes,
    "skybridge": outdoors.skybridge,
    "open_sky": outdoors.open_sky,
    "boss": arenas.boss,
    # The Boss dimension: the bossofthegame's last show (`boss_stage.py`).
    "boss_stage": boss_stage.boss_stage,
    # The Business dimension: Capital, the city doing business (`business.py`).
    "business": business.business,
    "business_office": business.business_office,
    # The Neural dimension: the Cortex and the Weights (`neural.py`).
    "neural": neural.neural,
    "neural_circuit": neural.neural_circuit,
    # The Central Hub: the Gate Authority's capital (`authority.py`).
    "authority": authority.authority,
    "authority_hall": authority.authority_hall,
    # The Unfinished dimension: the site the Boss's agents are still building (`unfinished.py`).
    "unfinished": unfinished.unfinished,
    "unfinished_void": unfinished.unfinished_void,
    # The Automaton dimension: the clockwork Works and the Life field (`automaton.py`).
    "automaton": automaton.automaton,
    "automaton_life": automaton.automaton_life,
    "automaton_tower": automaton.automaton_tower,
    "automaton_arena": automaton.automaton_arena,
    "noodly": noodly.noodly,
    # The Frontier dimension: Dry Dock in the Leaden Saddle (`frontier.py`).
    "frontier": western_cards.western_day(frontier.frontier),
    "frontier_refinery": western_cards.western_day(frontier.frontier_refinery),
    "frontier_interior": frontier.frontier_interior,
    # The Frontier's first slice: Halfway Siding, the gulch at speed, Clinker
    # Flats (`frontier_slice.py`).
    "frontier_siding": western_cards.western_day(frontier_slice.frontier_siding),
    "frontier_rails": frontier_slice.frontier_rails,
    "frontier_works": western_cards.western_day(frontier_slice.frontier_works),
    "math_town": math_town.math_town,
    "math_undercroft": math_town.undercroft,
    "math_interior": math_town.interior,
    "eclipse": arenas.eclipse,
    "evil_forest": evil.evil_forest,
    # The capital of the Evil dimension (`springtime.py`).
    "springtime": springtime.springtime,
    "starter": starter.starter,
    "castle_godwin": evil.castle_godwin,
    "castle_godwin_lab": evil.castle_godwin_lab,
    "castle_godwin_throne": evil.castle_godwin_throne,
    "military_tower": military_tower.military_tower,
    "pirate_port": pirate_port.pirate_port,
    "pirate_headland": pirate_port.pirate_headland,
    "ninja_village": ninja_village.ninja_village,
    # Level 1, Hobford: the hill country, its woods and the Creator's barn
    # (`hobford.py`).
    "hobford": hobford.hobford,
    "hobford_gateside": hobford.hobford_gateside,
    "mountain_pass": mountain_pass.mountain_pass,
    "barrow_vault": barrow_vault.barrow_vault,
    "mine_cut": elemental_mine.mine_cut,
    "mine_lode": elemental_mine.mine_lode,
    "hobford_woods": hobford.hobford_woods,
    "creator_workshop": hobford.creator_workshop,
    "orbital": orbital.orbital,
    "orbital_truss": orbital.orbital_truss,
    "eureka": eureka.eureka,
    "eureka_heights": eureka.eureka_heights,
    "art": art_dimension.art,
    "art_sketchbook": art_dimension.art_sketchbook,
    "art_inkfall": art_dimension.art_inkfall,
    "art_stacks": art_quarters.art_stacks,
    "art_resonance": art_quarters.art_resonance,
    "art_stage": art_quarters.art_stage,
    "art_forge": art_quarters.art_forge,
    # The History dimension: eight eras on one road, from the first farms
    # to the mills (`history_eras.py`).
    "history_crescent": history_eras.history_crescent,
    "history_nile": history_eras.history_nile,
    "history_classical": history_eras.history_classical,
    "history_silk": history_eras.history_silk,
    "history_steppe": history_eras.history_steppe,
    "history_monsoon": history_eras.history_monsoon,
    "history_sail": history_eras.history_sail,
    "history_industrial": history_eras.history_industrial,
    # The History dimension, second pass: the places of the first people and
    # the first farmers, one to each floor of the grid (`history_origins.py`).
    "history_savanna": history_origins.history_savanna,
    "history_green_sahara": history_origins.history_green_sahara,
    "history_ice_age": history_origins.history_ice_age,
    "history_megalith": history_origins.history_megalith,
    "history_northwoods": history_origins.history_northwoods,
    "history_indus": history_origins.history_indus,
    "history_yellow_river": history_origins.history_yellow_river,
    "history_maize": history_origins.history_maize,
    "history_sahul": history_origins.history_sahul,
    "history_highlands": history_origins.history_highlands,
    "history_painted_cave": history_origins.history_painted_cave,
    # The History dimension, third pass: the Americas and Oceania grow east
    # to the medieval column (`history_americas_pacific.py`).
    "history_olmec": history_americas_pacific.history_olmec,
    "history_maya": history_americas_pacific.history_maya,
    "history_caribbean": history_americas_pacific.history_caribbean,
    "history_lapita": history_americas_pacific.history_lapita,
    "history_open_ocean": history_americas_pacific.history_open_ocean,
    "history_rapa_nui": history_americas_pacific.history_rapa_nui,
    # The History dimension: the Atlantic world (`history_atlantic.py`).
    "history_benin": history_atlantic.history_benin,
    "history_saint_domingue": history_atlantic.history_saint_domingue,
    "history_gold_coast": history_atlantic.history_gold_coast,
    # The History dimension: South America (`history_south_america.py`).
    "history_andes": history_south_america.history_andes,
    "history_supe": history_south_america.history_supe,
    # The History dimension: Southeast Asia (`history_southeast_asia.py`).
    "history_wallacea": history_southeast_asia.history_wallacea,
    "history_austronesia": history_southeast_asia.history_austronesia,
    "history_red_river": history_southeast_asia.history_red_river,
    "history_strait": history_southeast_asia.history_strait,
    "history_borobudur": history_southeast_asia.history_borobudur,
    "history_angkor": history_southeast_asia.history_angkor,
    # The History dimension: the coasts of East Asia (`history_east_asia_coast.py`).
    "history_jomon": history_east_asia_coast.history_jomon,
    "history_taiwan": history_east_asia_coast.history_taiwan,
    "history_gyeongju": history_east_asia_coast.history_gyeongju,
    "history_hangzhou": history_east_asia_coast.history_hangzhou,
    "history_heian": history_east_asia_coast.history_heian,
    "history_hanyang": history_east_asia_coast.history_hanyang,
    # The History dimension: Bengal and the cotton (`history_bengal.py`).
    "history_dhaka_river": history_bengal.history_dhaka_river,
    "history_calcutta": history_bengal.history_calcutta,
    "history_dhaka_spring": history_bengal.history_dhaka_spring,
    # The History dimension: Brazil and Amazonia (`history_brazil.py`).
    "history_marajo": history_brazil.history_marajo,
    "history_palmares": history_brazil.history_palmares,
    "history_rio_1888": history_brazil.history_rio_1888,
    # The History dimension: Japan after Heian (`history_japan.py`).
    "history_kamakura": history_japan.history_kamakura,
    "history_meiji": history_japan.history_meiji,
    # The History dimension: Central Africa (`history_central_africa.py`).
    "history_ishango": history_central_africa.history_ishango,
    "history_mbanza_kongo": history_central_africa.history_mbanza_kongo,
    "history_matamba": history_central_africa.history_matamba,
    "history_congo_river_1900": history_central_africa.history_congo_river_1900,
    # The History dimension: Australia and Aotearoa (`history_oceania.py`).
    "history_willandra": history_oceania.history_willandra,
    "history_aotearoa": history_oceania.history_aotearoa,
    "history_tonga": history_oceania.history_tonga,
    "history_waitangi": history_oceania.history_waitangi,
    "history_sydney_cove": history_oceania.history_sydney_cove,
    # Budj Bim, in Gunditjmara country (`history_budj_bim.py`).
    "history_budj_bim": history_budj_bim.history_budj_bim,
    # The History dimension: Micronesia (`history_micronesia.py`).
    "history_marianas": history_micronesia.history_marianas,
    "history_marshalls": history_micronesia.history_marshalls,
    "history_nan_madol": history_micronesia.history_nan_madol,
    "history_yap": history_micronesia.history_yap,
    "history_nauru": history_micronesia.history_nauru,
    "history_bikini": history_micronesia.history_bikini,
}


#: The layer the game draws in front of the play. A scene can have none.
FOREGROUND = "foreground"


#: Each theme this package publishes: the scenes, and the two states of the
#: sky of the two-state room look, which has its own art.
LAYERS: tuple[str, ...] = (*LAYER_SIZE, FOREGROUND)

# These sources publish one reusable card, not a complete scene or flat image.
LAYER_SOURCES = {
    "noodly_valley_sky": ("sky", noodly_cards.noodly_valley_sky),
    "noodly_meatball_hills": ("far_backplate", noodly_cards.noodly_meatball_hills),
    "noodly_brothlehem_roofs": ("far_backplate", noodly_cards.noodly_brothlehem_roofs),
    "noodly_durum_paddies": ("near_background", noodly_cards.noodly_durum_paddies),
    "noodly_drying_racks": ("near_background", noodly_cards.noodly_drying_racks),
    "noodly_colander_ceiling": ("sky", noodly_cards.noodly_colander_ceiling),
    "noodly_rigatoni_spires": ("far_backplate", noodly_cards.noodly_rigatoni_spires),
    "noodly_macaroni_arcades": ("near_background", noodly_cards.noodly_macaroni_arcades),
    "noodly_spaghetti_curtains": ("near_background", noodly_cards.noodly_spaghetti_curtains),
    "fizzuvius_landmark": ("far_backplate", noodly_cards.fizzuvius_landmark),
    "fizzuvius_sugar_ridges": ("far_backplate", noodly_cards.fizzuvius_sugar_ridges),
    "fizzuvius_soda_springs": ("near_background", noodly_cards.fizzuvius_soda_springs),
    "fizzuvius_soda_channels": ("near_background", noodly_cards.fizzuvius_soda_channels),
    "abstract_hyperbolic_field": ("sky", abstract_cards.abstract_hyperbolic_field),
    "abstract_chromatic_field": ("sky", abstract_cards.abstract_chromatic_field),
    "abstract_monochrome_field": ("sky", abstract_cards.abstract_monochrome_field),
    "abstract_tessellated_ridges": ("far_backplate", abstract_cards.abstract_tessellated_ridges),
    "abstract_recursive_islands": ("far_backplate", abstract_cards.abstract_recursive_islands),
    "abstract_suspended_masonry": ("far_backplate", abstract_cards.abstract_suspended_masonry),
    "abstract_void_fragments": ("far_backplate", abstract_cards.abstract_void_fragments),
    "abstract_folded_land": ("far_backplate", abstract_cards.abstract_folded_land),
    "abstract_mobius_bands": ("near_background", abstract_cards.abstract_mobius_bands),
    "abstract_recursive_screens": ("near_background", abstract_cards.abstract_recursive_screens),
    "abstract_rotated_arcades": ("near_background", abstract_cards.abstract_rotated_arcades),
    "abstract_void_arcades": ("near_background", abstract_cards.abstract_void_arcades),
    "abstract_interwoven_ribbons": ("near_background", abstract_cards.abstract_interwoven_ribbons),
    "abstract_void_folds": ("near_background", abstract_cards.abstract_void_folds),
    "hub_night_sky": ("sky", hub_city.night_sky),
    "history_farm_clouded_sky": ("sky", history_agriculture_cards.history_farm_clouded_sky),
    "history_farm_warm_sky": ("sky", history_agriculture_cards.history_farm_warm_sky),
    "history_farm_highland_sky": ("sky", history_agriculture_cards.history_farm_highland_sky),
    "history_farm_chalk_downs": ("far_backplate", history_agriculture_cards.history_farm_chalk_downs),
    "history_farm_irrigation_plain": ("far_backplate", history_agriculture_cards.history_farm_irrigation_plain),
    "history_farm_river_floodplain": ("far_backplate", history_agriculture_cards.history_farm_river_floodplain),
    "history_farm_loess_banks": ("far_backplate", history_agriculture_cards.history_farm_loess_banks),
    "history_farm_upland_terraces": ("far_backplate", history_agriculture_cards.history_farm_upland_terraces),
    "history_farm_longhouses": ("near_background", history_agriculture_cards.history_farm_longhouses),
    "history_farm_adobe_village": ("near_background", history_agriculture_cards.history_farm_adobe_village),
    "history_farm_brick_quarters": ("near_background", history_agriculture_cards.history_farm_brick_quarters),
    "history_farm_earthen_courts": ("near_background", history_agriculture_cards.history_farm_earthen_courts),
    "history_farm_wheat_rows": ("near_background", history_agriculture_cards.history_farm_wheat_rows),
    "history_farm_millet_rows": ("near_background", history_agriculture_cards.history_farm_millet_rows),
    "history_farm_maize_rows": ("near_background", history_agriculture_cards.history_farm_maize_rows),
    "history_farm_date_groves": ("near_background", history_agriculture_cards.history_farm_date_groves),
    "hub_dense_skyline": ("far_backplate", hub_city.dense_skyline),
    "cortex_indigo_sky": ("sky", neural_cards.cortex_indigo_sky),
    "cortex_axon_web": ("far_backplate", neural_cards.cortex_axon_web),
    "cortex_cathedral_landmark": ("far_backplate", neural_cards.cortex_cathedral_landmark),
    "cortex_membrane_arches": ("near_background", neural_cards.cortex_membrane_arches),
    "cortex_dendrite_grove": ("near_background", neural_cards.cortex_dendrite_grove),
    "cortex_memory_gallery": ("near_background", neural_cards.cortex_memory_gallery),
    "weights_circuit_sky": ("sky", neural_cards.weights_circuit_sky),
    "weights_layered_networks": ("far_backplate", neural_cards.weights_layered_networks),
    "weights_memory_racks": ("far_backplate", neural_cards.weights_memory_racks),
    "weights_processor_bays": ("near_background", neural_cards.weights_processor_bays),
    "weights_conduit_bridges": ("near_background", neural_cards.weights_conduit_bridges),
    "weights_echo_screens": ("near_background", neural_cards.weights_echo_screens),
    "climate_storm_front": ("sky", climate_cards.climate_storm_front),
    "climate_storm_sea": ("sky", climate_cards.climate_storm_sea),
    "climate_rain_overcast": ("sky", climate_cards.climate_rain_overcast),
    "climate_winter_overcast": ("sky", climate_cards.climate_winter_overcast),
    "climate_dust_sky": ("sky", climate_cards.climate_dust_sky),
    "climate_alpine_massifs": ("far_backplate", climate_cards.climate_alpine_massifs),
    "climate_snowy_ridges": ("far_backplate", climate_cards.climate_snowy_ridges),
    "climate_dune_sea": ("far_backplate", climate_cards.climate_dune_sea),
    "climate_snow_firs": ("near_background", climate_cards.climate_snow_firs),
    "climate_snowdrift_banks": ("near_background", climate_cards.climate_snowdrift_banks),
    "climate_dry_scrub": ("near_background", climate_cards.climate_dry_scrub),
    "climate_valley_mist": ("foreground_atmosphere", climate_cards.climate_valley_mist),
    "climate_sea_fog": ("foreground_atmosphere", climate_cards.climate_sea_fog),
    "climate_windblown_dust": ("foreground_atmosphere", climate_cards.climate_windblown_dust),
    "interior_plaster_wall": ("sky", interior_cards.interior_plaster_wall),
    "interior_wainscot_wall": ("sky", interior_cards.interior_wainscot_wall),
    "interior_ashlar_wall": ("sky", interior_cards.interior_ashlar_wall),
    "interior_enamel_wall": ("sky", interior_cards.interior_enamel_wall),
    "interior_sash_windows": ("far_backplate", interior_cards.interior_sash_windows),
    "interior_lancet_windows": ("far_backplate", interior_cards.interior_lancet_windows),
    "interior_timber_ceiling": ("far_backplate", interior_cards.interior_timber_ceiling),
    "interior_vaulted_bays": ("far_backplate", interior_cards.interior_vaulted_bays),
    "interior_bookcases": ("near_background", interior_cards.interior_bookcases),
    "interior_reading_desks": ("near_background", interior_cards.interior_reading_desks),
    "interior_residential_furnishings": ("near_background", interior_cards.interior_residential_furnishings),
    "interior_workbenches": ("near_background", interior_cards.interior_workbenches),
    "interior_cabinet_banks": ("near_background", interior_cards.interior_cabinet_banks),
    "interior_waiting_benches": ("near_background", interior_cards.interior_waiting_benches),
    "hub_lowrise_skyline": ("far_backplate", hub_city.lowrise_skyline),
    "hobford_fair_sky": ("sky", fantasy_cards.hobford_fair_sky),
    "hobford_rolling_meadows": ("far_backplate", fantasy_cards.hobford_rolling_meadows),
    "hobford_hamlet_roofs": ("far_backplate", fantasy_cards.hobford_hamlet_roofs),
    "hobford_hedgerows": ("near_background", fantasy_cards.hobford_hedgerows),
    "hobford_oak_edge": ("near_background", fantasy_cards.hobford_oak_edge),
    "hobford_wildflower_edge": (FOREGROUND, fantasy_cards.hobford_wildflower_edge),
    "mountain_pass_snow_ridges": ("far_backplate", fantasy_cards.mountain_pass_snow_ridges),
    "mountain_pass_fir_shoulders": ("near_background", fantasy_cards.mountain_pass_fir_shoulders),
    "mountain_pass_rocky_heath": ("near_background", fantasy_cards.mountain_pass_rocky_heath),
    "hub_station_canopies": ("near_background", hub_city.station_canopies),
    "capital_sunset": ("sky", business_cards.capital_sunset),
    "capital_ladder_sky": ("sky", business_cards.capital_ladder_sky),
    "capital_corporate_ladder": ("far_backplate", business_cards.capital_corporate_ladder),
    "capital_financial_towers": ("far_backplate", business_cards.capital_financial_towers),
    "capital_commercial_roofs": ("far_backplate", business_cards.capital_commercial_roofs),
    "capital_plaza_arcades": ("near_background", business_cards.capital_plaza_arcades),
    # The Boss dimension's foyer and green room (`boss_backstage.py`).
    **boss_backstage.CARDS,
    "capital_college_fronts": ("near_background", business_cards.capital_college_fronts),
    "capital_airport_terminals": ("near_background", business_cards.capital_airport_terminals),
    "records_panel_wall": ("sky", business_cards.records_panel_wall),
    "records_archive_banks": ("far_backplate", business_cards.records_archive_banks),
    "records_window_gallery": ("far_backplate", business_cards.records_window_gallery),
    "records_open_plan": ("near_background", business_cards.records_open_plan),
    "records_executive_suites": ("near_background", business_cards.records_executive_suites),
    "records_pneumatic_network": ("near_background", business_cards.records_pneumatic_network),
    "hub_service_blocks": ("near_background", hub_city.service_blocks),
    "hub_platform_edge": (FOREGROUND, hub_city.foreground),
    "frontier_planet_sky": ("sky", western_cards.frontier_planet_sky),
    "frontier_open_sky": ("sky", western_cards.frontier_open_sky),
    "frontier_orbit_sky": ("sky", western_cards.frontier_orbit_sky),
    "frontier_orbit_land": ("far_backplate", western_cards.frontier_orbit_land),
    "frontier_mesa_country": ("far_backplate", western_cards.graded(western_cards.frontier_mesa_country)),
    "frontier_badland_ridges": ("far_backplate", western_cards.graded(western_cards.frontier_badland_ridges)),
    "frontier_sagebrush_flats": ("near_background", western_cards.graded(western_cards.frontier_sagebrush_flats)),
    "frontier_canyon_shelves": ("near_background", western_cards.graded(western_cards.frontier_canyon_shelves)),
    "frontier_capital_skyline": ("far_backplate", western_cards.graded(western_cards.frontier_capital_skyline)),
    "frontier_rail_corridor": ("near_background", western_cards.graded(western_cards.frontier_rail_corridor)),
    "frontier_siding_houses": ("near_background", western_cards.graded(western_cards.frontier_siding_houses)),
    "frontier_mine_yards": ("near_background", western_cards.graded(western_cards.frontier_mine_yards)),
    "frontier_scrub_edge": (FOREGROUND, western_cards.graded(western_cards.frontier_scrub_edge)),
    "undertown_dry_wall": ("sky", undertown.dry_service_wall),
    "undertown_collector_wall": ("sky", undertown.collector_wall),
    "undertown_utility_mains": ("far_backplate", undertown.utility_mains),
    "eureka_open_day": ("sky", science_cards.eureka_open_day),
    "eureka_institute_district": ("far_backplate", science_cards.eureka_institute_district),
    "eureka_instrument_yards": ("near_background", science_cards.eureka_instrument_yards),
    "eureka_glass_laboratories": ("near_background", science_cards.eureka_glass_laboratories),
    "science_lab_wall": ("sky", science_cards.science_lab_wall),
    "science_alarm_wall": ("sky", science_cards.science_alarm_wall),
    "science_cooling_banks": ("far_backplate", science_cards.science_cooling_banks),
    "science_instrument_benches": ("near_background", science_cards.science_instrument_benches),
    "science_optical_bays": ("near_background", science_cards.science_optical_bays),
    "science_element_chambers": ("near_background", science_cards.science_element_chambers),
    "science_overhead_services": (FOREGROUND, science_cards.science_overhead_services),
    "science_mineral_wall": ("sky", science_cards.science_mineral_wall),
    "science_crystal_outcrops": ("near_background", science_cards.science_crystal_outcrops),
    "undertown_stone_vaults": ("near_background", undertown.stone_vaults),
    "undertown_stone_piers": ("near_background", undertown.stone_piers),
    "art_stacks_paper_horizon": ("sky", art_quarter_cards.stacks_paper_horizon),
    "art_stacks_shelf_cliffs": ("far_backplate", art_quarter_cards.stacks_shelf_cliffs),
    "art_stacks_book_hills": ("far_backplate", art_quarter_cards.stacks_book_hills),
    "art_stacks_binding_grove": ("near_background", art_quarter_cards.stacks_binding_grove),
    "art_resonance_cloudsea": ("sky", art_quarter_cards.resonance_cloudsea),
    "art_resonance_organ_city": ("far_backplate", art_quarter_cards.resonance_organ_city),
    "art_resonance_staff_bridges": ("near_background", art_quarter_cards.resonance_staff_bridges),
    "art_resonance_keyboard_terrace": ("near_background", art_quarter_cards.resonance_keyboard_terrace),
    "art_stage_dusk": ("sky", art_quarter_cards.stage_dusk),
    "art_stage_amphitheatre_tiers": ("far_backplate", art_quarter_cards.stage_amphitheatre_tiers),
    "art_stage_scenery_flats": ("near_background", art_quarter_cards.stage_scenery_flats),
    "art_stage_proscenium": ("near_background", art_quarter_cards.stage_proscenium),
    "art_forge_blueprint_wall": ("sky", art_quarter_cards.forge_blueprint_wall),
    "art_forge_kiln_banks": ("far_backplate", art_quarter_cards.forge_kiln_banks),
    "art_forge_loom_halls": ("near_background", art_quarter_cards.forge_loom_halls),
    "art_forge_making_benches": ("near_background", art_quarter_cards.forge_making_benches),
    "undertown_overhead_rail": (FOREGROUND, undertown.foreground_rail),
    "foundry_firebrick": ("sky", basement_foundry.firebrick),
    "foundry_service_bays": ("far_backplate", basement_foundry.service_bays),
    "foundry_furnace_recesses": ("far_backplate", basement_foundry.furnace_recesses),
    "foundry_steel_framing": ("near_background", basement_foundry.steel_framing),
    "math_clear_sky": ("sky", math_cards.math_clear_sky),
    "depth_exhibit_city": ("sky", layering_exhibit.distant_tower),
    "depth_exhibit_garden": ("near_background", layering_exhibit.garden_tower),
    "depth_exhibit_tower": (FOREGROUND, layering_exhibit.foreground_tower),
    "hotel_town_dusk": ("sky", hotel_depth.town_at_dusk),
    "hotel_square_sky": ("sky", hotel_depth.square_sky),
    "hotel_square_spire": ("far_backplate", hotel_depth.square_spire),
    "hotel_arcade_depth": ("near_background", hotel_depth.hotel_arcades),
    "hotel_corridor_balustrade": (FOREGROUND, hotel_depth.corridor_balustrade),
    "hotel_corridor_colonnade": ("near_background", hotel_depth.corridor_colonnade),
    "hotel_corridor_conservatory": ("near_background", hotel_depth.corridor_conservatory),
    "hotel_corridor_dawn": ("sky", hotel_depth.corridor_dawn),
    "hotel_corridor_gallery": ("near_background", hotel_depth.corridor_gallery),
    "hotel_corridor_moonlight": ("sky", hotel_depth.corridor_moonlight),
    "hotel_corridor_verdigris": (FOREGROUND, hotel_depth.corridor_verdigris),
    "hotel_reception_canopy": (FOREGROUND, hotel_depth.reception_canopy),
    "hotel_theatre_loges": ("sky", hotel_depth.theatre_loges),
    "hotel_theatre_canopy": (FOREGROUND, hotel_depth.theatre_canopy),
    "hotel_spectral_distance": ("sky", hotel_depth.spectral_distance),
    "hotel_spectral_arcade": ("near_background", hotel_depth.spectral_arcade),
    "hotel_spectral_canopy": (FOREGROUND, hotel_depth.spectral_canopy),
    "math_polyhedral_ridges": ("far_backplate", math_cards.math_polyhedral_ridges),
    "math_terraced_quarters": ("far_backplate", math_cards.math_terraced_quarters),
    "math_academic_courts": ("near_background", math_cards.math_academic_courts),
    "math_viaduct": ("near_background", math_cards.math_viaduct),
    "math_mosaic_gardens": ("near_background", math_cards.math_mosaic_gardens),
    "math_hotel_wall": ("sky", math_cards.math_hotel_wall),
    "math_spectral_wall": ("sky", math_cards.math_spectral_wall),
    "math_hotel_doors": ("far_backplate", math_cards.math_hotel_doors),
    "math_spectral_doors": ("far_backplate", math_cards.math_spectral_doors),
    "math_hotel_galleries": ("near_background", math_cards.math_hotel_galleries),
    "math_spectral_galleries": ("near_background", math_cards.math_spectral_galleries),
    "math_undercroft_mosaics": ("far_backplate", math_cards.math_undercroft_mosaics),
    "foundry_pipe_galleries": ("near_background", basement_foundry.pipe_galleries),
    "subterranean_earth_wall": ("sky", subterranean_cards.subterranean_earth_wall),
    "subterranean_deep_wall": ("sky", subterranean_cards.subterranean_deep_wall),
    "subterranean_thermal_wall": ("sky", subterranean_cards.subterranean_thermal_wall),
    "subterranean_solution_arches": ("far_backplate", subterranean_cards.subterranean_solution_arches),
    "subterranean_river_channel": ("far_backplate", subterranean_cards.subterranean_river_channel),
    "subterranean_lava_tube": ("far_backplate", subterranean_cards.subterranean_lava_tube),
    "subterranean_root_canopy": ("near_background", subterranean_cards.subterranean_root_canopy),
    "subterranean_riverbank": ("near_background", subterranean_cards.subterranean_riverbank),
    "subterranean_lava_shelves": ("near_background", subterranean_cards.subterranean_lava_shelves),
    "subterranean_ore_seams": ("near_background", subterranean_cards.subterranean_ore_seams),
    "subterranean_geode_faces": ("near_background", subterranean_cards.subterranean_geode_faces),
    "subterranean_flowstone_banks": ("near_background", subterranean_cards.subterranean_flowstone_banks),
    "foundry_overhead_rail": (FOREGROUND, basement_foundry.foreground),
    "forest_bamboo_culms": ("near_background", forest_grove.bamboo_near),
    "forest_broadleaf_trees": ("near_background", forest_grove.broadleaf_near),
    "voyage_high_sky": ("sky", voyage_cards.voyage_high_sky),
    "voyage_upper_air": ("sky", voyage_cards.voyage_upper_air),
    "voyage_cloud_floor": ("far_backplate", voyage_cards.voyage_cloud_floor),
    "voyage_cloud_race": ("near_background", voyage_cards.voyage_cloud_race),
    "voyage_far_isles": ("far_backplate", voyage_cards.voyage_far_isles),
    "voyage_lagoon": ("near_background", voyage_cards.voyage_lagoon),
    "pirate_evening_sea": ("sky", pvn_cards.pirate_evening_sea),
    "pirate_coastal_islands": ("far_backplate", pvn_cards.pirate_coastal_islands),
    "pirate_lighthouse_landmark": ("far_backplate", pvn_cards.pirate_lighthouse_landmark),
    "pirate_hillside_town": ("far_backplate", pvn_cards.pirate_hillside_town),
    "pirate_quay_warehouses": ("near_background", pvn_cards.pirate_quay_warehouses),
    "pirate_moored_ships": ("near_background", pvn_cards.pirate_moored_ships),
    "ninja_mountain_dusk": ("sky", pvn_cards.ninja_mountain_dusk),
    "ninja_cedar_ridges": ("far_backplate", pvn_cards.ninja_cedar_ridges),
    "ninja_minka_roofs": ("far_backplate", pvn_cards.ninja_minka_roofs),
    "ninja_pagoda_landmark": ("far_backplate", pvn_cards.ninja_pagoda_landmark),
    "ninja_compound_halls": ("near_background", pvn_cards.ninja_compound_halls),
    "ninja_maple_walk": ("near_background", pvn_cards.ninja_maple_walk),
    "forest_ferns": (FOREGROUND, forest_grove.fern_foreground),
    "history_rift_dawn": ("sky", history_landscape_cards.history_rift_dawn),
    "history_rift_escarpments": ("far_backplate", history_landscape_cards.history_rift_escarpments),
    "history_rift_thorn_groves": ("near_background", history_landscape_cards.history_rift_thorn_groves),
    "history_sahara_morning": ("sky", history_landscape_cards.history_sahara_morning),
    "history_sahara_lake_country": ("far_backplate", history_landscape_cards.history_sahara_lake_country),
    "history_sahara_reed_shore": ("near_background", history_landscape_cards.history_sahara_reed_shore),
    "history_glacial_twilight": ("sky", history_landscape_cards.history_glacial_twilight),
    "history_glacial_ridges": ("far_backplate", history_landscape_cards.history_glacial_ridges),
    "history_glacial_moraine": ("near_background", history_landscape_cards.history_glacial_moraine),
    "history_sahul_twilight": ("sky", history_landscape_cards.history_sahul_twilight),
    "history_sahul_red_escarpments": ("far_backplate", history_landscape_cards.history_sahul_red_escarpments),
    "history_sahul_gum_woodland": ("near_background", history_landscape_cards.history_sahul_gum_woodland),
    "history_highlands_clouds": ("sky", history_landscape_cards.history_highlands_clouds),
    "history_highlands_forest_ridges": ("far_backplate", history_landscape_cards.history_highlands_forest_ridges),
    "history_highlands_fern_gardens": ("near_background", history_landscape_cards.history_highlands_fern_gardens),
    "forest_overcast": ("sky", botanical_cards.forest_overcast),
    "authority_clear_day": ("sky", authority_cards.authority_clear_day),
    "authority_ivory_towers": ("far_backplate", authority_cards.authority_ivory_towers),
    "authority_floating_islands": ("far_backplate", authority_cards.authority_floating_islands),
    "authority_civic_bridges": ("near_background", authority_cards.authority_civic_bridges),
    "authority_transit_viaduct": ("near_background", authority_cards.authority_transit_viaduct),
    "authority_plaza_gardens": ("near_background", authority_cards.authority_plaza_gardens),
    "authority_city_window_view": ("sky", authority_cards.authority_city_window_view),
    "authority_cream_wall": ("sky", authority_cards.authority_cream_wall),
    "authority_window_gallery": ("far_backplate", authority_cards.authority_window_gallery),
    "authority_concourse_columns": ("near_background", authority_cards.authority_concourse_columns),
    "authority_baggage_conveyor": ("near_background", authority_cards.authority_baggage_conveyor),
    "authority_manifest_counters": ("near_background", authority_cards.authority_manifest_counters),
    "authority_address_archives": ("near_background", authority_cards.authority_address_archives),
    "forest_flowering_grove": ("near_background", botanical_cards.forest_flowering_grove),
    "forest_conifer_stands": ("near_background", botanical_cards.forest_conifer_stands),
    "forest_mossy_ferns": (FOREGROUND, botanical_cards.forest_mossy_ferns),
    "primeval_ash_sky": ("sky", botanical_cards.primeval_ash_sky),
    "primeval_distant_woodland": ("far_backplate", botanical_cards.primeval_distant_woodland),
    "primeval_tree_ferns": ("near_background", botanical_cards.primeval_tree_ferns),
    "primeval_cycad_groves": ("near_background", botanical_cards.primeval_cycad_groves),
    "primeval_araucaria_woods": ("near_background", botanical_cards.primeval_araucaria_woods),
    "primeval_fern_edge": (FOREGROUND, botanical_cards.primeval_fern_edge),
    "cove_moonlit_sea": ("sky", cove_coast.moonlit_sea),
    "cove_islands": ("far_backplate", cove_coast.islands),
    "cove_rocky_shelves": ("near_background", cove_coast.rocky_shelves),
    "godwin_ash_sky": ("sky", fascist_cards.godwin_ash_sky),
    "godwin_fortress_landmark": ("far_backplate", fascist_cards.godwin_fortress_landmark),
    "godwin_dead_ridges": ("far_backplate", fascist_cards.godwin_dead_ridges),
    "godwin_hamlet_roofs": ("far_backplate", fascist_cards.godwin_hamlet_roofs),
    "fascist_civic_blocks": ("far_backplate", fascist_cards.fascist_civic_blocks),
    "godwin_moor_reeds": ("near_background", fascist_cards.godwin_moor_reeds),
    "godwin_allotment_fences": ("near_background", fascist_cards.godwin_allotment_fences),
    "fascist_civic_arcades": ("near_background", fascist_cards.fascist_civic_arcades),
    "fascist_stone_wall": ("sky", fascist_cards.fascist_stone_wall),
    "fascist_hall_colonnade": ("far_backplate", fascist_cards.fascist_hall_colonnade),
    "fascist_records_grilles": ("far_backplate", fascist_cards.fascist_records_grilles),
    "fascist_service_storage": ("near_background", fascist_cards.fascist_service_storage),
    "cove_mangroves": ("near_background", cove_coast.mangrove_shore),
    "cove_shore_grass": (FOREGROUND, cove_coast.foreground),
    "water_lit_depths": ("sky", water_reef.lit_water),
    "terrain_humid_haze": ("sky", geology_cards.terrain_humid_haze),
    "terrain_volcanic_haze": ("sky", geology_cards.terrain_volcanic_haze),
    "terrain_shield_ridges": ("far_backplate", geology_cards.terrain_shield_ridges),
    "terrain_sedimentary_escarpments": ("far_backplate", geology_cards.terrain_sedimentary_escarpments),
    "terrain_basalt_cliffs": ("far_backplate", geology_cards.terrain_basalt_cliffs),
    "terrain_flooded_lowlands": ("far_backplate", geology_cards.terrain_flooded_lowlands),
    "terrain_sandstone_mesas": ("far_backplate", geology_cards.terrain_sandstone_mesas),
    "terrain_horsetail_marsh": ("near_background", geology_cards.terrain_horsetail_marsh),
    "terrain_scale_tree_swamp": ("near_background", geology_cards.terrain_scale_tree_swamp),
    "terrain_broken_basalt": ("near_background", geology_cards.terrain_broken_basalt),
    "terrain_travertine_pools": ("near_background", geology_cards.terrain_travertine_pools),
    "terrain_sediment_shelves": ("near_background", geology_cards.terrain_sediment_shelves),
    "terrain_redstone_shelves": ("near_background", geology_cards.terrain_redstone_shelves),
    "water_drowned_reef": ("far_backplate", water_reef.distant_reef),
    "starlight_open_sky": ("sky", magical_cards.starlight_open_sky),
    "starlight_rolling_hills": ("far_backplate", magical_cards.starlight_rolling_hills),
    "starlight_rooftop_quarters": ("far_backplate", magical_cards.starlight_rooftop_quarters),
    "starlight_star_orchard": ("near_background", magical_cards.starlight_star_orchard),
    "starlight_moon_arcades": ("near_background", magical_cards.starlight_moon_arcades),
    "stardune_morning_sky": ("sky", magical_cards.stardune_morning_sky),
    "stardune_rolling_sands": ("far_backplate", magical_cards.stardune_rolling_sands),
    "stardune_oasis_groves": ("near_background", magical_cards.stardune_oasis_groves),
    "stardune_lantern_road": ("near_background", magical_cards.stardune_lantern_road),
    "starless_quiet_wall": ("sky", magical_cards.starless_quiet_wall),
    "starless_cavern_ribs": ("far_backplate", magical_cards.starless_cavern_ribs),
    "starless_star_nests": ("near_background", magical_cards.starless_star_nests),
    "aquatic_shallow_light": ("sky", aquatic_cards.aquatic_shallow_light),
    "aquatic_green_water": ("sky", aquatic_cards.aquatic_green_water),
    "aquatic_abyssal_blue": ("sky", aquatic_cards.aquatic_abyssal_blue),
    "aquatic_tidal_day": ("sky", aquatic_cards.aquatic_tidal_day),
    "aquatic_reef_escarpments": ("far_backplate", aquatic_cards.aquatic_reef_escarpments),
    "aquatic_submerged_canyon": ("far_backplate", aquatic_cards.aquatic_submerged_canyon),
    "aquatic_distant_kelp": ("far_backplate", aquatic_cards.aquatic_distant_kelp),
    "aquatic_estuary_flats": ("far_backplate", aquatic_cards.aquatic_estuary_flats),
    "aquatic_plate_reef": ("near_background", aquatic_cards.aquatic_plate_reef),
    "aquatic_seagrass_meadow": ("near_background", aquatic_cards.aquatic_seagrass_meadow),
    "aquatic_ribbon_kelp": ("near_background", aquatic_cards.aquatic_ribbon_kelp),
    "aquatic_pondweed_beds": ("near_background", aquatic_cards.aquatic_pondweed_beds),
    "aquatic_tidepool_rocks": ("near_background", aquatic_cards.aquatic_tidepool_rocks),
    "aquatic_estuary_reeds": ("near_background", aquatic_cards.aquatic_estuary_reeds),
    "space_starfield": ("sky", space_cards.space_starfield),
    "space_nebula": ("sky", space_cards.space_nebula),
    "space_ringed_giant_sky": ("sky", space_cards.space_ringed_giant_sky),
    "space_planet_horizon": ("sky", space_cards.space_planet_horizon),
    "space_ringed_giant": ("far_backplate", space_cards.space_ringed_giant),
    "space_rocky_moon": ("far_backplate", space_cards.space_rocky_moon),
    "space_airless_ridges": ("far_backplate", space_cards.space_airless_ridges),
    "space_ice_ridges": ("far_backplate", space_cards.space_ice_ridges),
    "space_distant_station": ("far_backplate", space_cards.space_distant_station),
    "space_regolith_shelves": ("near_background", space_cards.space_regolith_shelves),
    "space_ice_fractures": ("near_background", space_cards.space_ice_fractures),
    "space_solar_trusses": ("near_background", space_cards.space_solar_trusses),
    "space_pressure_modules": ("near_background", space_cards.space_pressure_modules),
    "space_service_trusses": ("near_background", space_cards.space_service_trusses),
    "space_observation_ports": ("near_background", space_cards.space_observation_ports),
    "water_sandy_bed": ("far_backplate", water_reef.sandy_bed),
    "water_coral_garden": ("near_background", water_reef.coral_garden),
    "art_wash_sky": ("sky", art_cards.art_wash_sky),
    "art_pigment_mesas": ("far_backplate", art_cards.art_pigment_mesas),
    "art_pigment_town": ("far_backplate", art_cards.art_pigment_town),
    "art_brush_grove": ("near_background", art_cards.art_brush_grove),
    "art_sculpture_terraces": ("near_background", art_cards.art_sculpture_terraces),
    "art_gallery_wall": ("sky", art_cards.art_gallery_wall),
    "art_framed_works": ("far_backplate", art_cards.art_framed_works),
    "art_studio_easels": ("near_background", art_cards.art_studio_easels),
    "art_paper_sky": ("sky", art_cards.art_paper_sky),
    "art_folded_pages": ("far_backplate", art_cards.art_folded_pages),
    "art_graphite_studies": ("near_background", art_cards.art_graphite_studies),
    "art_inkstone_wall": ("sky", art_cards.art_inkstone_wall),
    "art_ink_channels": ("near_background", art_cards.art_ink_channels),
    "maritime_warehouse_roofs": ("far_backplate", industry_cards.maritime_warehouse_roofs),
    "industry_brick_mill_skyline": ("far_backplate", industry_cards.industry_brick_mill_skyline),
    "industry_sawtooth_skyline": ("far_backplate", industry_cards.industry_sawtooth_skyline),
    "industry_bulk_silos": ("far_backplate", industry_cards.industry_bulk_silos),
    "maritime_granite_quay": ("near_background", industry_cards.maritime_granite_quay),
    "maritime_timber_pier": ("near_background", industry_cards.maritime_timber_pier),
    "maritime_warehouse_fronts": ("near_background", industry_cards.maritime_warehouse_fronts),
    "industry_brick_warehouse_fronts": ("near_background", industry_cards.industry_brick_warehouse_fronts),
    "industry_watermill_bank": ("near_background", industry_cards.industry_watermill_bank),
    "industry_sawtooth_works": ("near_background", industry_cards.industry_sawtooth_works),
    "industry_loading_gantry": ("near_background", industry_cards.industry_loading_gantry),
    "industry_freight_shelter": ("near_background", industry_cards.industry_freight_shelter),
    "industry_pump_gallery": ("near_background", industry_cards.industry_pump_gallery),
    "water_kelp_forest": ("near_background", water_reef.kelp_forest),
    "architecture_terracotta_quarters": ("far_backplate", architecture_cards.architecture_terracotta_quarters),
    "architecture_slate_quarters": ("far_backplate", architecture_cards.architecture_slate_quarters),
    "architecture_ivory_quarters": ("far_backplate", architecture_cards.architecture_ivory_quarters),
    "architecture_limestone_arcade": ("near_background", architecture_cards.architecture_limestone_arcade),
    "architecture_ivory_colonnade": ("near_background", architecture_cards.architecture_ivory_colonnade),
    "architecture_brick_aqueduct": ("near_background", architecture_cards.architecture_brick_aqueduct),
    "architecture_stone_aqueduct": ("near_background", architecture_cards.architecture_stone_aqueduct),
    "architecture_pointed_cloister": ("near_background", architecture_cards.architecture_pointed_cloister),
    "architecture_rubble_fortifications": ("near_background", architecture_cards.architecture_rubble_fortifications),
    "architecture_timber_palisade": ("near_background", architecture_cards.architecture_timber_palisade),
    "architecture_timber_market": ("near_background", architecture_cards.architecture_timber_market),
    "architecture_stucco_market": ("near_background", architecture_cards.architecture_stucco_market),
    "water_seagrass": (FOREGROUND, water_reef.foreground),
    "automaton_works_sky": ("sky", automaton_cards.automaton_works_sky),
    "automaton_clockwork_skyline": ("far_backplate", automaton_cards.automaton_clockwork_skyline),
    "automaton_aqueduct": ("near_background", automaton_cards.automaton_aqueduct),
    "automaton_workshop_rows": ("near_background", automaton_cards.automaton_workshop_rows),
    "automaton_factory_hall": ("sky", automaton_cards.automaton_factory_hall),
    "automaton_machine_bays": ("near_background", automaton_cards.automaton_machine_bays),
    "automaton_service_gantry": (FOREGROUND, automaton_cards.automaton_service_gantry),
    "automaton_life_sky": ("sky", automaton_cards.automaton_life_sky),
    "automaton_cell_terraces": ("far_backplate", automaton_cards.automaton_cell_terraces),
    "automaton_cell_lattice": ("far_backplate", automaton_cards.automaton_cell_lattice),
    "automaton_cell_towers": ("near_background", automaton_cards.automaton_cell_towers),
    "automaton_cell_relays": ("near_background", automaton_cards.automaton_cell_relays),
    "automaton_cell_edge": (FOREGROUND, automaton_cards.automaton_cell_edge),
}
# These scenes supply finished panels at the original resolution.
ARCHIVE = {"museum_first_morning": first_morning.render}
THEMES: tuple[str, ...] = (*SCENES, *ARCHIVE, *room_look_sky.THEME_KEYS, *LAYER_SOURCES)


def layer_keys(theme: str) -> tuple[str, ...]:
    if theme in LAYER_SOURCES:
        return (LAYER_SOURCES[theme][0],)
    return LAYERS


def output_layers(theme: str) -> tuple[str, ...]:
    return layer_keys(theme) if theme in LAYER_SOURCES else (*LAYERS, "flat")


def render(theme_key: str, layer_key: str, size: int | None = None) -> Image.Image | None:
    """The published picture of one layer of one scene. `size` is for a test
    or a quick look: a scene is the same picture at each size. `None` for a
    foreground the scene does not have."""
    if theme_key in ARCHIVE:
        if layer_key == FOREGROUND:
            return None
        panel = ARCHIVE[theme_key](layer_key)
        return panel.resize((size, size), Image.Resampling.LANCZOS) if size else panel
    output_size = size or published_side(layer_key)
    if theme_key in LAYER_SOURCES:
        slot, paint = LAYER_SOURCES[theme_key]
        if layer_key != slot:
            raise ValueError(f"{theme_key} supplies only {slot}")
        native = foregrounds.SIZE if slot == FOREGROUND else LAYER_SIZE[slot]
        art = Art(size or native, theme_key, slot)
        blur = .5 * art.size / native if slot == FOREGROUND else LAYER_BLUR[slot]
        return art.publish(paint(art), blur=blur, opaque=slot == "sky", output_size=output_size)
    if layer_key == FOREGROUND:
        return foregrounds.render(theme_key)
    if theme_key in room_look_sky.THEME_KEYS:
        return room_look_sky.render_look_layer(theme_key, layer_key)
    art = Art(size or LAYER_SIZE[layer_key], theme_key, layer_key)
    layer = SCENES[theme_key](layer_key, art)
    return art.publish(layer, blur=LAYER_BLUR[layer_key], opaque=layer_key == "sky", output_size=output_size)


#: The panel of each layer as the game draws it: `(panel scale, factor along,
#: factor up and down)`
#: (`RUNTIME_PARALLAX_LAYERS` in `ambition_render`).
RUNTIME = {
    "sky": (1.20, 0.10, 0.10),
    "far_backplate": (1.34, 0.20, 0.20),
    "near_background": (1.52, 0.42, 0.42),
    "foreground_atmosphere": (1.72, 0.60, 0.60),
    FOREGROUND: (2.20, 1.00, 0.10),
}


# Soft layers need fewer samples than architecture near the play area.
LAYER_DETAIL = {
    "sky": 0.5,
    "far_backplate": 0.55,
    "near_background": 0.7,
    "foreground_atmosphere": 0.25,
    # Ink lines nearer than the play: they are not soft.
    FOREGROUND: 0.8,
}


def published_side(layer: str) -> int:
    grid = foregrounds.SIZE if layer == FOREGROUND else LAYER_SIZE[layer]
    coverage = RUNTIME[layer][0]
    return panel_side(coverage, LAYER_DETAIL[layer], grid * SUPERSAMPLE)


def view(layers: dict[str, Image.Image], size: tuple[int, int] = (1280, 720), camera: tuple[float, float] = (0.0, 0.0)) -> Image.Image:
    """What the game shows of a scene in a view of `size`. `camera` is where
    the camera is in its room: -1 is the left or the top, 1 the right or the
    bottom. This is the arithmetic of `sync_parallax_transform_to_camera`."""
    w, h = size
    out = Image.new("RGBA", size, (0, 0, 0, 255))
    for key, (panel_scale, factor, factor_y) in RUNTIME.items():
        if layers.get(key) is None:
            continue
        panel = max(w, h) * panel_scale
        travel = ((panel - w) * 0.5, (panel - h) * 0.5)
        centre = (panel * 0.5 + camera[0] * travel[0] * factor, panel * 0.5 + camera[1] * travel[1] * factor_y)
        image = layers[key].resize((int(panel), int(panel)), Image.BILINEAR)
        box = (int(centre[0] - w * 0.5), int(centre[1] - h * 0.5))
        out.alpha_composite(image.crop((box[0], box[1], box[0] + w, box[1] + h)))
    return out


def spatial_view(layers, size, room_size, height, camera, placements):
    """Draw a head-on preview at a fixed height on the play plane."""
    width = height * size[0] / size[1]
    pixels_per_unit = size[1] / height
    tan_half_fov = math.tan(math.radians(11))
    eye = height / (2 * tan_half_fov)
    design_eye = 320 / (2 * tan_half_fov)
    out = Image.new("RGBA", size, (0, 0, 0, 255))
    for key, (panel_scale, factor, _) in RUNTIME.items():
        if layers.get(key) is None:
            continue
        if key in placements:
            place = placements[key]
            x, y = place["center"]
            panel_w, panel_h = place["extent"]
            depth = place["depth"]
        else:
            x, y = 0, 0
            depth = -140 if key == FOREGROUND else 150 * (1 / factor - 1)
            extra = depth / design_eye
            span = max(568 * panel_scale * (1 + extra),
                       room_size[0] + 568 * max(extra, 0),
                       room_size[1] + 320 * max(extra, 0))
            panel_w, panel_h = span, span
        if eye + depth <= 1:
            continue
        scale = eye / (eye + depth)
        screen_scale = scale * pixels_per_unit
        drawn = layers[key].resize(
            (max(1, round(panel_w * screen_scale)), max(1, round(panel_h * screen_scale))),
            Image.BILINEAR,
        ).convert("RGBA")
        left = round((x - camera[0] - panel_w / 2) * screen_scale + width * pixels_per_unit / 2)
        top = round((camera[1] - y - panel_h / 2) * screen_scale + size[1] / 2)
        out.alpha_composite(drawn, (left, top))
    return out


#: The side of the flat backdrop, in pixels: the one picture a tier that draws
#: no parallax shows behind the play, fixed to the view (`ParallaxLayerAsset::Flat`
#: in `ambition_sprite_sheet`). Small, as the tier is for low-power machines.
FLAT_SIDE = 512


def flat(layers: dict[str, Image.Image | None]) -> Image.Image:
    """The flat backdrop of a scene: what a square view shows of it with the
    camera at the middle of its room, without the foreground (it is in front of
    the play, and a flat backdrop is behind it). Drawn at twice its size and
    made smaller, so its edges are as smooth as the layers'."""
    behind = {key: image for key, image in layers.items() if key != FOREGROUND}
    big = view(behind, (FLAT_SIDE * 2, FLAT_SIDE * 2))
    return big.resize((FLAT_SIDE, FLAT_SIDE), Image.LANCZOS)
