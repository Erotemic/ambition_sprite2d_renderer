"""Render the standalone Fia head review plates (stdlib SVG authoring)."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ambition_sprite2d_renderer.targets.characters._fia_head_art import *  # noqa: F401,F403,E402

if __name__ == "__main__":
    main()
