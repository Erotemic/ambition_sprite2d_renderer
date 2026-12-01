"""Report repeated authoring helper definitions for review."""

import argparse
import ast
from collections import defaultdict
from pathlib import Path


ANGLE_NAMES = {"angle", "angle_between", "angle_of", "beam_angle", "deg", "theta", "turn", "direction_degrees"}
NAMES = {
    "Canvas", "add", "sub", "mul", "norm", "unit", "perp", "rot", "rotate",
    "rotate_point", "vec", "polar", "clamp", "smooth", "smoothstep", "lerp",
    "mix", "interpolate", "interp", "lerp_tuple", "track", "smooth_track", "phase", "frame_phase",
    "lerp_point", "lerp_color", "lerp_color_clamped", "mix_color", "rgbmix",
    "bezier", "draw_curve", "two_bone_ik", "two_bone_ik_points",
} | ANGLE_NAMES
CHECKED = {(Path("authoring/rig.py"), name) for name in ("add", "sub", "mul", "lerp", "lerp_point", "direction_degrees")}
CHECKED |= {(Path("authoring/common_draw.py"), name) for name in ("lerp_color", "lerp_color_clamped", "mix_color")}


def _signature(node: ast.FunctionDef | ast.ClassDef):
    if ast.get_docstring(node) is not None:
        del node.body[0]
    if isinstance(node, ast.FunctionDef) and not node.decorator_list:
        args = node.args
        if not (args.defaults or args.kwonlyargs or args.vararg or args.kwarg):
            if len(node.body) == 1 and isinstance(node.body[0], ast.Return):
                expr = node.body[0].value
                tuple_call = (isinstance(expr, ast.Call) and isinstance(expr.func, ast.Name)
                              and expr.func.id in {"tuple", "lerp_color"})
                degrees_call = (isinstance(expr, ast.Call) and isinstance(expr.func, ast.Attribute)
                                and expr.func.attr == "degrees")
                if isinstance(expr, (ast.BinOp, ast.Tuple)) or tuple_call or degrees_call:
                    names = {arg.arg: f"#{i}" for i, arg in enumerate(args.posonlyargs + args.args)}
                    for child in ast.walk(expr):
                        if isinstance(child, ast.Name) and child.id in names:
                            child.id = names[child.id]
                    return len(names), ast.dump(expr)
    node.name = "_"
    return ast.dump(node)


def groups(root: Path):
    definitions = defaultdict(list)
    for owner in ("core", "authoring", "chargen", "targets"):
        for path in sorted((root / owner).rglob("*.py")):
            tree = ast.parse(path.read_text(), filename=str(path))
            top_level = set(tree.body)
            for node in ast.walk(tree):
                names = NAMES if node in top_level else ANGLE_NAMES
                if not isinstance(node, (ast.FunctionDef, ast.ClassDef)) or node.name.strip("_") not in names:
                    continue
                location = (path.relative_to(root), node.lineno, node.name)
                definitions[_signature(node)].append(location)
    return sorted(locations for locations in definitions.values() if len(locations) > 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--check", action="store_true", help="Fail if a checked helper has a copy")
    args = parser.parse_args()
    groups_found = groups(args.source)
    checked = 0
    for locations in groups_found:
        if any((path, name) in CHECKED for path, _, name in locations):
            checked += 1
            print("Use the canonical helper:")
        for path, line, name in locations:
            print(f"{path}:{line} {name}")
        print()
    print(f"{len(groups_found)} groups of matching definitions, {checked} checked duplicates")
    return int(args.check and checked > 0)


if __name__ == "__main__":
    raise SystemExit(main())
