"""List the source drawings that each selected row needs."""

from .body import build
from .geometry import VIEW_BY_KEY
from .sheets import COMPOSED, row_demand


def _bob(module):
    doc = module.BobDocument()
    for row, frames, _ in module.ROWS:
        if row in COMPOSED:
            views = {module.TURN_VIEW[v] for v, _ in COMPOSED[row]}
        else:
            views = {module.motion.pose_at(row, doc.frame_time(row, i, frames))[1] for i in range(frames)}
        yield row, {"front_3q" if v == "quarter" else v for v in views}


def _oiler(module):
    for row, _, _ in module.BASE_ROWS:
        if row == "turnaround":
            files = {filename for filename, _ in module.TURN_VIEWS}
        elif row == "transform":
            yield row, {"front", "front_3q"}
            continue
        else:
            files = {module.CLIP_SOURCE[row][0]}
        yield row, {f.removeprefix("oiler_").removesuffix(".rig.json").removesuffix("_left")
                     .replace("three_quarter", "front_3q") for f in files}


def _svg(module):
    view = module._prepared().binding.rig_view
    for name, _, _ in module._doc().rows():
        yield name, {view}


def _scout(module):
    for name, count, _ in module.ROWS:
        row, _ = module._row(name)
        views = set()
        for frame in range(count):
            if frame in module.FRONT_FRAMES.get(row, ()):
                views.add("front")
            elif row in module.BACK_ROWS or frame in module.BACK_FRAMES.get(row, ()):
                views.add("back")
            elif row in module.PURE_SIDE_ROWS:
                views.add("side")
            else:
                views.add("front_3q")
        yield name, views


def rows(targets=()):
    """Use the same motion libraries and view selection as publication."""
    from ..targets.characters import (
        alice_v2, bob_v2, clause, eve_sculpted, fia, floyd, geppetto,
        mallory_analyst, mallory_heart_of_gold, mallory_malice, oiler,
        townsfolk, wren, wren_hooded, director, medic, officer, officer_buff,
        performer, player_robot_v3, player_robot_v3_costumes, pointed_polygon, projectile_polygon,
        pugnacious_polygon, void_pointed_polygon, void_projectile_polygon,
        void_pugnacious_polygon,
    )
    named = {m.TARGET_NAME: m for m in (
        eve_sculpted, floyd, mallory_analyst, mallory_heart_of_gold, mallory_malice,
    )}
    band = {m.TARGET_NAME: m for m in (clause, geppetto, wren, wren_hooded)}
    custom = {bob_v2.TARGET_NAME: (bob_v2, _bob), oiler.TARGET_NAME: (oiler, _oiler)}
    for name in (player_robot_v3.TARGET_NAME, *player_robot_v3_costumes.TARGETS):
        custom[name] = (player_robot_v3, _scout)
    for module in (director, medic, officer, officer_buff, performer, pointed_polygon,
                   projectile_polygon, pugnacious_polygon):
        custom[module.TARGET_NAME] = (module, _svg)
    for module in (void_pointed_polygon, void_projectile_polygon, void_pugnacious_polygon):
        custom[module.VOID.target] = (module.VOID.source, _svg)
    available = (named.keys() | fia.TARGETS.keys() | townsfolk.TARGETS.keys()
                 | band.keys() | custom.keys() | {alice_v2.TARGET_NAME})
    missing = sorted(set(targets) - available)
    if missing:
        raise ValueError(f"No chargen view report for {', '.join(missing)}")
    for target in sorted(targets or available):
        if target in custom:
            module, views = custom[target]
            for name, drawings in views(module):
                yield target, name, " ".join(sorted(drawings))
            continue
        if target in band:
            library, selected = band[target].render.source_rows()
        elif target == alice_v2.TARGET_NAME:
            library = alice_v2.alice_library(build(alice_v2.load_spec()))
            selected = alice_v2.ROWS
        elif target in named:
            module = named[target]
            library = module.motion_library(module.character_spec())
            selected = module.ROWS
        elif target in fia.TARGETS:
            library = fia.motion_library(target, build(fia.load_spec(target)))
            selected = fia._rows(target)
        else:
            spec, game = townsfolk.load(townsfolk.TARGETS[target]["data"][0])
            library = townsfolk._instrument_library(build(spec), game)
            selected = townsfolk.publication_rows(game)
        for name in dict.fromkeys(selected):
            if target in fia.TARGETS:
                demand = fia.fia_demand([name], library, keep_idle=False)
            else:
                demand = row_demand([name], library, tuple(VIEW_BY_KEY), keep_idle=False)
            yield target, name, " ".join(sorted(demand))
