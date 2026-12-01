"""Report repeated authoring helper definitions for review."""

import argparse
import ast
from collections import defaultdict
from pathlib import Path


NAMES = {
    "Canvas", "add", "sub", "mul", "norm", "unit", "perp", "rot", "rotate",
    "rotate_point", "vec", "polar", "clamp", "smooth", "smoothstep", "lerp",
    "mix", "lerp_tuple", "track", "smooth_track", "phase", "frame_phase",
    "bezier", "draw_curve", "two_bone_ik", "two_bone_ik_points",
}


def groups(root: Path):
    definitions = defaultdict(list)
    for owner in ("core", "authoring", "targets"):
        for path in sorted((root / owner).rglob("*.py")):
            tree = ast.parse(path.read_text(), filename=str(path))
            for node in tree.body:
                if not isinstance(node, (ast.FunctionDef, ast.ClassDef)) or node.name not in NAMES:
                    continue
                location = f"{path.relative_to(root)}:{node.lineno} {node.name}"
                node.name = "_"
                if ast.get_docstring(node) is not None:
                    del node.body[0]
                definitions[ast.dump(node)].append(location)
    return sorted(locations for locations in definitions.values() if len(locations) > 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path(__file__).resolve().parents[1])
    groups_found = groups(parser.parse_args().source)
    for locations in groups_found:
        print("\n".join(locations), end="\n\n")
    print(f"{len(groups_found)} groups of matching definitions")


if __name__ == "__main__":
    main()
