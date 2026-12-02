"""Check the draw calls in the sprite renderer and its authoring code."""
from __future__ import annotations

import ast
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent / "ambition_sprite2d_renderer"


def test_no_raw_imagedraw_on_content_paths() -> None:
    bad = []
    for directory in ("core", "authoring", "targets"):
        for path in sorted((PKG / directory).rglob("*.py")):
            source = path.read_text()
            if "ImageDraw" not in source:
                continue
            lines = source.splitlines()
            for node in ast.walk(ast.parse(source, filename=str(path))):
                match node:
                    case ast.Call(func=ast.Attribute(value=ast.Name(id="ImageDraw"), attr="Draw"), lineno=number):
                        line = lines[number - 1]
                        if "# raw-draw-ok:" not in line:
                            bad.append(f"{path.relative_to(PKG)}:{number}: {line.strip()}")
    assert not bad, (
        "ImageDraw.Draw replaces destination alpha. Use blending_draw for "
        "content. Add # raw-draw-ok: and a reason at each intentional call.\n  "
        + "\n  ".join(bad)
    )
