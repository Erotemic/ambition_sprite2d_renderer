"""A prop with one frame shows nothing that lives or moves.

The rule is `AGENTS.md`, "First rule for props". This test reads the code that
draws each one-frame `Piece` (its draw function, the parts bound to it, and the
helper functions of this package that they call, two levels down). It looks for
words for things that live or move, in names, strings, docstrings and comments.
A word is not proof, so each function that has one is in `REVIEWED`, with the
words that a person looked at and what the art shows.

The scan sees only what the code says. It does not see a drawing with no such
word, and it does not see a prop that is not a `Piece`. Look at the sheet.
"""

from __future__ import annotations

import functools
import importlib
import inspect
import pkgutil
import re
import types

import ambition_sprite2d_renderer.targets.props as PROPS
from ambition_sprite2d_renderer.targets.props._district_props import Piece

RULE = "A prop with one frame shows nothing that lives or moves (AGENTS.md, \"First rule for props\")."

WORDS = re.compile(
    r"(?<![a-z])("
    # Living things, and parts of them.
    r"eyes?|eyeballs?|creatures?|insects?|spiders?|beetles?|flies|bees?|moths?|butterfl(?:y|ies)|worms?|snails?|crabs?"
    r"|mouse|mice|rats?|cats?|dogs?|birds?|pigeons?|crows?|ravens?|owls?|gulls?|chickens?|hens?|ducks?|bats?|fish|frogs?|lizards?|snakes?"
    r"|people|person|crowds?|spectators?|engineers?|asleep|sleepy|sleeping|alive|sleeps|smiles?|smiling|wink\w*|blink\w*|firefl(?:y|ies)|tentacles?|(?:it|they|he|she) can see"
    r"|looks? (?:out|at (?:you|us))|peeps?|peers?"
    # Fire, smoke and lightning.
    r"|fires?|flames?|torch(?:es)?|candles?|smok(?:e|es|ing)|steam(?:s|ing)?|plumes?|vapou?r|sparks?|sparking|lightning|discharge"
    # Water.
    r"|rain|raindrops?|drips?|dripping|waterfalls?|cascades?|fountains?|spill(?:s|ing)?|splash(?:es)?|foam|bubbl(?:es?|ing)"
    # Cloth in the wind, the sky, and pictures that change.
    r"|flags?|pennants?|bunting|washing|laundry|clouds?|screens?|monitors?|heartbeat|pulses?"
    r")(?![a-z])", re.I)

HERE = PROPS.__name__.rsplit(".", 2)[0]

#: `module.function`, or the name of a piece, to "words: what the art shows".
REVIEWED: dict[str, str] = {
    "_authority_baggage_art.tag": "eye: the hole of a paper tag",
    "authority_baggage_cloud": "cloud: an old target name; the art is a rolled blanket",
    "authority_concourse_props.baggage_lift": "screen: a colour; steady lamps on the lift",
    "authority_concourse_props.info_booth": "screen: a monitor with a fixed page",
    "authority_plaza_props._blossom_cluster": "screen: the display of the game",
    "authority_plaza_props._garden_planter": "spills: plants over the edge of a planter",
    "barrow_masonry._weight": "eye: a lifting eye",
    "business_associates_fire_escape": "fire: a fire escape",
    "business_associates_props.associates_escape": "fire: a fire escape",
    "business_associates_props.lane_brokerage": "fire: the way to a fire escape",
    "business_exchange_props.stage": "flags, screen: flags that hang with no wind; a blank screen, its slides are `business_summit_slide`",
    "business_slop_props.tanks": "person: who can stand on it",
    "business_supply_bunting": "bunting: paper flags in a shop, with no wind",
    "business_supply_props.bunting": "bunting, flags: paper flags in a shop, with no wind",
    "business_supply_props.rack": "person: who can stand on it",
    "business_supply_props.shelves": "person: what a person can need",
    "business_walk_props.grating": "fire: the landing of a fire escape",
    "business_write_off_props.pawn_front": "people: other people's things",
    "business_write_off_props.pawn_shelves": "people: what people left",
    "business_write_off_props.pawn_wall_goods": "fish: a stuffed fish on a board",
    "castle_guild_props.room": "candle, candles, flame: the candles; each flame is `candle_flame`",
    "castle_kitchens_props.room": "fire, flames, mouse, steam: logs and embers, a hole in the wall; the flames and the steam are loops",
    "castle_throne_backdrop.wall": "cloud, rain: an overcast night sky; the comment says that no rain is drawn",
    "cove_skyship_pennant": "pennant: a painted board under a deck",
    "elemental_mine.cage": "eye: a lifting eye",
    "elemental_mine.hopper": "discharge: the outlet of a hopper",
    "elemental_mine.screen": "dogs, screen: a steel shutter and its latches",
    "eureka_ascent_props.notice": "screen: a dark display; the map writes on it",
    "eureka_collider_props.console": "screens: the grids; the pictures are `collider_console_screens`",
    "eureka_lab_equipment.pigeon_coop": "pigeon: an empty coop with straw",
    "eureka_lab_pigeon_coop": "pigeon: an empty coop with straw",
    "eureka_plant_props.boiler": "fire, flames: coals; the flames are `eureka_boiler_fire`",
    "eureka_plant_props.header": "steam: a pipe and its label",
    "eureka_plant_props.west_equipment": "discharge: the outlet pipe of a pump",
    "eureka_props.observatory_mount": "worm: a worm gear",
    "eureka_props.range_rocket": "flame: the trench under a rocket",
    "eureka_qed_props.control_booth": "screens: dark screens; the pictures are `qed_booth_screens`",
    "eureka_qed_props.monitor": "monitor, screen: the still room shows it dark or with a test card; `qed_monitor_rack` moves",
    "eureka_qed_props.production": "monitor: dark screens; the pictures are `qed_monitor_rack`",
    "eureka_tether_props.car": "screen: a steady row of lamps",
    "eureka_tether_props.instrument_panel": "screen: a dark display; the map writes on it",
    "evil_bakery_props.brick_oven": "fire: embers; the fire is the engine's",
    "evil_catacombs_props._ossuary_bays": "eye: the sockets of skulls",
    "evil_catacombs_props.catacomb_vault": "drips: dry stains on a wall",
    "evil_catacombs_props.shrine_walk": "candle, drips, flame: hard wax; the flame is `candle_flame`",
    "evil_inn_props.crypt_room": "candle, candles, flame: the candles; each flame is `candle_flame`",
    "evil_inn_props.inn_room": "candle, candles, fire, flame, flames: logs and embers; the flames are `inn_fire` and `candle_flame`",
    "evil_ossuary_props.room": "candle, flame: the candles; each flame is `candle_flame`",
    "evil_workshop_props.boiler": "steam: a relief valve; the steam is `castle_workshop_boiler_steam`",
    "fantasy_country_props.cottage_hearth": "fire: coals and logs; the fire is the engine's",
    "fantasy_country_props.junk_heap": "screen: a broken television, off",
    "fantasy_country_props.watch_tower": "pennant: a bare pole; the pennant is `hill_tower_pennant`",
    "frontier_cinder_reach._seam": "fire: a hot crack that glows and does not flicker",
    "frontier_cinder_reach.rock_back": "fire: the strength of the glow of hot cracks",
    "frontier_cinder_reach.rock_back.draw": "fire: the strength of the glow of hot cracks",
    "frontier_dunes.fire_escape": "fire: a fire escape",
    "frontier_dunes_fire_escape": "fire: a fire escape",
    "frontier_glass_flats._veins": "lightning: glass that an old strike left in the rock",
    "frontier_glass_flats.wall_of_glass": "cloud: a noise pattern in glass",
    "frontier_high_country.span": "drips: wet stains under a joint",
    "frontier_line_train.coach.draw": "people: luggage on a rack",
    "frontier_line_train.engine": "smoke: the comment says that the smoke is not in it",
    "frontier_line_train.tipped_wagon": "spill: a heap of coal",
    "frontier_props.cracking_tower": "flame: the tip of the stack; the flame is `frontier_cracking_flare`",
    "frontier_props.lookout_summit": "flag: a bare pole; the flag is `frontier_lookout_flag`",
    "frontier_props.pad_freighter": "eyes: lashing eyes on a hull",
    "frontier_props.refinery_tanks": "discharge: an outlet pipe",
    "frontier_sage_basin._line": "washing: a bare line; the washing is `frontier_sage_washing`",
    "frontier_sage_basin.camp": "fire, washing: logs and a bare line; both loops are their own pieces",
    "frontier_salt_plain.drift": "eye: the height of the player's eye",
    "frontier_salt_plain.heaps.draw": "spill: a heap of salt",
    "frontier_salt_speedway.stand": "bunting, flags: a bare line; the flags are `frontier_salt_bunting`",
    "frontier_salt_speedway.tower": "flag: a bare pole; the flag is `frontier_salt_flag`",
    "frontier_salt_works._crust": "drips: hard salt",
    "frontier_salt_works.chapel": "people: a carved frieze",
    "frontier_slice_props.empty_engine_bay": "smoke: a stain on a wall",
    "frontier_slice_props.furnace_house": "fire, flames, smoke: coals; the flames and the smoke are loops",
    "frontier_slice_props.hettie_garage": "eye: a lifting eye",
    "frontier_slice_props.row_pump": "washing: a bare line; the washing is `frontier_row_washing`",
    "frontier_slice_props.rustler": "eye, smoke: a headlamp; the smoke is `frontier_rustler_smoke`",
    "frontier_wreckers_cut.crane_beam": "crab: the trolley of a crane",
    "gate_outpost_props.access_panel": "screen: a panel with a fixed sign",
    "gate_outpost_props.barracks": "washing: the washing is `ga_washing`",
    "gate_outpost_props.watchtower": "pennant: the pennant is `ga_pennant`",
    "gnu_ton_works_props.chandelier": "candle, candles, flame: candles that do not burn; each flame is `candle_flame`",
    "goblin_camp_props._grin": "eyes: a mark painted on a tent",
    "heights_star_clouds.star": "asleep, eye: the face option; only `star_line` uses it, which moves",
    "heights_star_clouds.star_cloud.draw": "cloud: a solid platform with the shape of a cloud",
    "hill_hen_house": "hen: a hen house with no hen in it",
    "hill_village_props._smithy_forge": "smoke: a smoke hood",
    "hill_village_props._smithy_loft": "eye: the closed eye of a hook",
    "hill_village_props.hen_house": "hen, hens: a hen house with no hen in it",
    "hill_village_props.shepherds_hut": "sleeping: a sleeping loft",
    "hill_village_props.terrace_bank": "people: people who stand in front of it",
    "hill_village_props.terrace_wall.draw": "drip: a drip course of masonry",
    "hill_village_props.watch_tower": "pennant: the pennant is `hill_tower_pennant`",
    "hobford_farm_props.hay_barn": "owl: an empty hole in the thatch",
    "item_pickups._spare_battery": "lightning: a mark on a battery",
    "jean_house_props.range_": "steam: a stove with a pot and a hood; its note says that there is no steam",
    "jungle_props.ribcage": "eye: the socket of a skull",
    "jungle_station_props.specimen_jar.draw": "lizard: the bones of a lizard",
    "magical_pond_props.hearth": "fire: embers; the fire is the engine's",
    "magical_pond_props.mailbox": "flag: the metal arm of a mailbox",
    "magical_pond_props.round_door": "frog: a brass knocker",
    "magical_pond_props.shelf": "frog: a glazed ornament",
    "magical_props.hollow_rib": "sleeping: a stone ramp over the sleeping stars, which are loops",
    "magical_props.lamp": "asleep: the colour of a lamp that is going out",
    "magical_void_props.banner": "creature, lizard: a heraldic sign on cloth, indoors",
    "magical_void_props.gate": "lizard: a sign cut in a gate",
    "magical_void_props.lizard_shape": "lizard: the outline for the signs",
    "math_conjectures_props.room": "candle: a candle burned to nothing",
    "math_hotel_furniture.housekeeping_cart": "laundry, plumes: a laundry bag and a feather duster",
    "math_hotel_furniture.painting_hylbert": "eyes: a framed portrait",
    "mine_lock_screen": "screen: a steel shutter",
    "morinu_dog_bed": "dog: an empty dog bed",
    "morinu_dog_bowls": "dog: a dog's bowls",
    "morinu_house_props.dog_bed": "dog: an empty dog bed",
    "morinu_house_props.dog_bowls": "dog: a dog's bowls",
    "morinu_house_props.door_shelf": "dogs: the dogs' toys",
    "morinu_house_props.futon": "dog: a dog's toy",
    "morinu_house_props.pot_hook": "fish: a wooden fish that holds the hook",
    "morinu_house_props.robot_dock": "dogs: the empty dock of the robot dogs",
    "morinu_house_props.shoji": "screens: paper doors",
    "morinu_house_props.smoke_window": "smoke: the slatted window that smoke goes out by, with none in it",
    "morinu_house_props.tea_table": "dog: the bite in a cushion",
    "morinu_smoke_window": "smoke: the slatted window that smoke goes out by, with none in it",
    "neural_echo_screens": "screens: the wall behind the monitors, with no picture",
    "neural_props.callosum_caps": "spark: a steady line of lamps",
    "neural_props.echo_screens": "monitor, screens: the wall and the rails of the monitors",
    "ninja_forest_props.camp": "fire, fires, smoke: coals; the smoke is `forest_kiln_smoke`, the fire is the engine's",
    "ninja_interior_props.tea_guest_screen": "screen: a folding screen",
    "ninja_interior_props.tea_kitchen_door": "steam: a printed sign on a door curtain",
    "ninja_interior_props.tea_shelf": "cat: a clay cat",
    "ninja_village_props.fallen_cedar": "crows: an empty nest",
    "ninja_village_props.minka": "screens: paper windows",
    "ninja_village_props.watch_house": "fire: a fire bell",
    "ninja_way_props.west": "sleeping: a sleeping mat",
    "noodle_caldera_bubble_car": "bubble: a lift car",
    "noodle_fizzuvius_caldera_props.bubble_car": "bubble, foam: the round lamps of a lift car",
    "noodle_fizzuvius_caldera_props.mint_vent": "foam: a colour of the ring of a vent",
    "noodle_fizzy_flats_props.spring": "bubbles: the docstring says that they are a loop",
    "noodle_kitchen_arena_props.stove": "fire: the mouth of a stove; the fire is the engine's",
    "noodly_hazards.meatball": "drips: thick sauce on a meatball",
    "noodly_nave_props.nave": "pennants: cloth that hangs indoors",
    "orbital_deck_props.viewer": "eye: an eyepiece",
    "orbital_station.screen": "screen: a dark display; the map writes on it",
    "orbital_terminus_props.hall": "person, screen: the size of a door; a display with a fixed page",
    "orbital_terminus_props.planet_view": "cloud: a planet seen from far away",
    "pirate_cellars_props.vault": "chicken, fire, flames: an empty crate; coals, the flames are `cellars_still_fire`",
    "pirate_cove_props.skyship_pennant": "pennant: a painted board under a deck",
    "pirate_hoard_candle": "candle: the flame is the engine's",
    "pirate_loft_props.room": "flag, flags, smile, smiling: new flags that dry indoors, with their painted skulls",
    "pirate_loft_props.skull": "flag, smile: the painted skull of a flag",
    "pirate_port_props.brig": "crow, flag, pennants: a crow's nest, a bare pole and a bare rope; the cloth is loops",
    "pirate_port_props.harbour_house": "bunting, flags: a bare line; the flags are `port_harbour_bunting`",
    "pirate_port_props.manifest_page": "gull: a footprint on a page",
    "pirate_port_props.painted_board": "fish: a sign",
    "pirate_port_props.tavern_meal": "fish, foam: a cooked meal",
    "pirate_port_props.waterfront_west": "laundry: a bare line; the washing is `port_waterfront_laundry`",
    "pirate_reef_props.false_light": "crow: a lantern in the box of a crow's nest",
    "pirate_reef_props.reef_rock": "gulls: what stained the rock",
    "pirate_sky_props._nest": "crow: a crow's nest, which is empty; the flag is `sky_lookout_flag`",
    "pirate_sky_props._wing": "bat: a wing of sailcloth on spars; its baskets are empty, and the fires are the engine's",
    "pirate_tunnel_props.hoard_candle": "candle, flame: the flame is the engine's",
    "primeval_amber_props.gem": "bubbles: bubbles in solid amber",
    "primeval_amber_props.room": "beetle, bubbles, flag, insect: fossils in amber; a survey marker",
    "primeval_fossil_props.seep_lookout": "pennant: a bare post; the pennant is `ridge_seep_pennant`",
    "primeval_props.brazier": "fire, flames: coals; the flames are `primeval_brazier_fire`",
    "primeval_tar_props.dig_camp": "screen: a sieve",
    "primeval_tar_props.pools": "bubble, bubbles: the comment says that they are `tar_pits_bubble`",
    "primeval_treetops_props.canopy_west_tree": "screen: not aligned to the display",
    "primeval_volcano_props.volcano": "bubbles: bright spots on the lava, which glows",
    "ranger_station_lizard_jar": "lizard: the bones of a lizard in a jar",
    "shadow_dojo_props.wall_bay": "screen: a paper wall",
    "springtime_props.academy": "smoke: the colour of the easels in the windows",
    "springtime_props.city_gate": "pennant: a heavy banner that hangs on a stone gate",
    "springtime_props.joints": "eye: the reader's eye",
    "springtime_props.pennant": "pennant: a heavy banner that hangs on stone",
    "springtime_props.pic_faces": "eye: a painting",
    "springtime_props.pic_storm": "eyes: a painting",
    "springtime_props.topiary_hound": "dog: a hedge cut to a shape",
    "star_cloud_160": "cloud: a solid platform with the shape of a cloud",
    "star_cloud_192": "cloud: a solid platform with the shape of a cloud",
    "star_cloud_232": "cloud: a solid platform with the shape of a cloud",
    "star_cloud_272": "cloud: a solid platform with the shape of a cloud",
    "tea_guest_screen": "screen: a folding screen",
    "unfinished_props.gauges": "cloud, rain: the signs on the dial of a gauge",
    "voyage_isle_props._buried": "fish: a fossil in the rock",
    "voyage_isle_props._store": "birds: shiny things in a heap",
    "voyage_isle_props.blooms": "bird: tall flowers",
    "voyage_isle_props.palm": "birds: an empty nest on a palm",
    "voyage_isle_props.wreck": "looks out: a wrecked hull and its carved figurehead",
    "voyage_rival_props._hold": "people: cargo in a hold",
    "voyage_ship_props._hull": "fire, looks out: iron troughs of coal, and a gun in its port; the fires are the engine's",
    "voyage_ship_props._wing": "fire: empty iron baskets on spars; the fires are the engine's",
    "voyage_ship_props.deck_dressing": "fire, torch: a cold torch behind glass",
    "voyage_ship_props.docks_ship_near": "fires: a wing with empty baskets, and a gangway",
    "voyage_ship_props.hull_bow": "flame: a figurehead that is carved in wood",
    "voyage_ship_props.oil_buckets": "fire, flame: buckets with a painted mark",
    "voyage_ship_props.rig_main": "crow: a crow's nest, which is empty",
    "voyage_ship_props.skull": "flame: the captain's painted mark",
    "voyage_ship_props.stays": "pennants: they hang with no wind",
    "war_room_props.relay": "screen: a screen with no signal; the signal is `war_room_relay_trace`",
}


def _functions(draw, depth, seen):
    """`draw`, the functions bound to it, and the functions of this package
    that they call, `depth` levels down."""
    while isinstance(draw, functools.partial):
        for bound in (*draw.args, *draw.keywords.values()):
            yield from _functions(bound, depth, seen)
        draw = draw.func
    if not isinstance(draw, types.FunctionType):
        return
    draw = inspect.unwrap(draw)
    if draw in seen or not draw.__module__.startswith(HERE):
        return
    seen.add(draw)
    yield draw
    for cell in draw.__closure__ or ():
        try:
            held = cell.cell_contents
        except ValueError:
            continue
        for bound in held if isinstance(held, (list, tuple)) else [held]:
            yield from _functions(bound, depth, seen)
    if not depth:
        return
    codes = [draw.__code__]
    for code in codes:
        codes += [const for const in code.co_consts if isinstance(const, types.CodeType)]
        for name in code.co_names:
            yield from _functions(draw.__globals__.get(name), depth - 1, seen)


@functools.lru_cache(None)
def _source(function):
    try:
        return inspect.getsource(function)
    except (OSError, TypeError):
        return ""


def _words(text):
    """The words of `text`; `fire_box` and `fireBox` count as two words each."""
    text = re.sub(r"([a-z])([A-Z])", r"\1 \2", text).replace("_", " ")
    return {word.lower() for word in WORDS.findall(text)}


def _moves(targets, name, piece):
    """Whether the sheet of `name` has a loop. A module can put a loop in the
    place of the still drawing of a piece."""
    rows = (targets.get(name) or {}).get("rows") or ()
    return piece.frames > 1 or any(row[0] == "idle" and row[1] > 1 for row in rows)


def scan():
    """`{function or piece name: (words, piece)}` for the still pieces."""
    found, done = {}, set()
    for info in pkgutil.iter_modules(PROPS.__path__):
        module = importlib.import_module(f"{PROPS.__name__}.{info.name}")
        targets = getattr(module, "TARGETS", None) or {}
        for table in list(vars(module).values()):
            if not isinstance(table, dict):
                continue
            for name, piece in table.items():
                if not isinstance(piece, Piece) or name in done:
                    continue
                done.add(name)
                if _moves(targets, name, piece):
                    continue
                if _words(name):
                    found.setdefault(name, (_words(name), name))
                for function in _functions(piece.draw, 2, set()):
                    words = _words(_source(function))
                    if words:
                        found.setdefault(f"{function.__module__.rsplit('.', 1)[1]}.{function.__qualname__.replace('.<locals>', '')}", (words, name))
    return found


def _allowed(entry):
    return {word.strip() for word in entry.split(":", 1)[0].split(",")}


def test_still_props_show_nothing_alive():
    problems = []
    for key, (words, piece) in sorted(scan().items()):
        new = words - _allowed(REVIEWED.get(key, ""))
        if new:
            problems.append(f"  {key} (piece `{piece}`): {', '.join(sorted(new))}")
    assert not problems, (
        f"{RULE}\n" + "\n".join(problems) +
        "\nLook at the art. If it shows the thing, remove it, or draw it as its own looping piece"
        "\n(`_toon_loops.body(...)`, `Piece(..., frames=N, frame_ms=M)`), or use a character or an engine effect."
        "\nIf the word means something else, add the function and the word to REVIEWED in this file, with the reason.")


def test_the_review_has_no_old_entries():
    """An entry whose word is gone from the art must go too, or it lets the
    word come back with no review."""
    found = scan()
    old = [f"  {key}: {', '.join(sorted(gone))}" for key, entry in sorted(REVIEWED.items())
           if (gone := _allowed(entry) - found.get(key, (set(), ""))[0])]
    assert not old, "Remove these words from REVIEWED: no still prop has them now.\n" + "\n".join(old)
