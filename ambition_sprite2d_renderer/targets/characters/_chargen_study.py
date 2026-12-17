"""Publish a character whose production art is its CharGen study.

A study (``experiments/<name>_chargen``) builds the character on the native
CharGen rig: its spec, motion library, head art and props, through its own
``write(out_dir, *, clips=...)``. The production target keeps the character's
identity (its ``ACTOR_METADATA``: names, descriptions, bindings, barks, tags)
and its published row names, so the game reads the same sheet contract; this
module turns the study into that sheet, its canonical still and its
portraits.

The metadata loses ``sockets``: they were fixed points in the old frame, and
a CharGen sheet publishes per-frame head and hand tracks instead.
"""

from __future__ import annotations

import argparse
import tempfile
from pathlib import Path
from typing import Callable, Dict, List, Mapping, Sequence, Tuple

from ...chargen import sheets

#: ``write(out_dir, clips)`` of a study: the rigs (``CharacterFiles``) holding ``clips``.
Write = Callable[[Path, Sequence[str]], object]


def metadata(old: dict) -> dict:
    """The production identity, without the old frame's fixed sockets."""
    return {key: value for key, value in old.items() if key != "sockets"}


def publish(write: Write, spec, *, target: str, metadata: dict, rows: Sequence[str], out_dir: Path) -> List[Path]:
    """The gameplay sheet: every row in ``rows``, drawn from the study's rigs."""
    out_dir = Path(out_dir)
    files = write(out_dir, tuple(rows))
    return sheets.publish_sheet(spec, out_dir, files.rigs, target=target, metadata=metadata, rows=list(rows),
                                mirrored=getattr(files, "mirrored_rigs", None) or None)


def canonical(write: Write, *, target: str, out_dir: Path) -> Path:
    """The canonical still: the first idle frame, with the study's own head and props."""
    from ...authoring.sheet_build import write_canonical

    with tempfile.TemporaryDirectory(prefix=f"{target}-canonical-") as scratch:
        files = write(Path(scratch), ("idle",))
        sheet = sheets.RiggedCharacter(files.rigs, ("idle",))
        return write_canonical(target, sheet.rows(), sheet.render_frame, Path(out_dir))


def portraits(write: Write, *, target: str, out_dir: Path, clips: Mapping[str, Tuple[str, int, bool]],
              still: str, size: Tuple[int, int] = (256, 320)) -> List[Path]:
    """A portrait sheet of named clips, each made of a sheet row:
    ``name -> (row, frames, looping)``. ``frames`` are taken evenly across the
    row and keep its pace; one frame that does not loop is a still. Each
    frame is framed on the head where the rig puts it in that frame."""
    from ...authoring.portrait import FaceGuide, PortraitClip, render_framed_portrait, write_portrait_sheet

    rows = tuple(dict.fromkeys(("idle", *(row for row, _frames, _loop in clips.values()))))
    with tempfile.TemporaryDirectory(prefix=f"{target}-portraits-") as scratch:
        files = write(Path(scratch), rows)
        sheet = sheets.RiggedCharacter(files.rigs, rows)
        counts = {name: frames for name, frames, _ms in sheet.rows()}
        pace = {name: ms for name, _frames, ms in sheet.rows()}

        # The rig's head joint is a point at the base of the skull, so the
        # portrait is sized by the figure: its height standing (the first idle
        # frame), with the face above that joint.
        _left, top, _right, bottom = sheet.render_frame("idle", 0, counts["idle"]).getbbox()
        standing = float(bottom - top)

        def one(row: str, i: int):
            image = sheet.render_frame(row, i, counts[row])
            doc = sheet.docs[sheet.views[row]]
            k = float(doc.frame.get("render_scale", 1))
            world, _ = doc.solve(row, doc.frame_time(row, i, counts[row]))
            x, y = world["head"].origin
            cx, cy = x * k, y * k - 0.075 * standing
            face = FaceGuide(center_x=cx, center_y=cy, width=0.15 * standing, height=0.17 * standing,
                             source_width=float(image.width), source_height=float(image.height))
            view = 0.40 * standing
            return render_framed_portrait(image, face, output_size=size, view_width=view, center_y=cy + view * 0.1)

        built: Dict[str, PortraitClip] = {}
        for name, (row, frames, looping) in clips.items():
            count = counts[row]
            picks = [min(count - 1, (i * count) // frames) for i in range(frames)]
            images = tuple(one(row, i) for i in picks)
            ms = pace[row] * count / frames
            built[name] = (PortraitClip.still(images[0]) if len(images) == 1 and not looping
                           else PortraitClip(images, duration_ms=int(ms), looping=looping))
        return write_portrait_sheet(target, built, Path(out_dir), still_clip=still)


def cli(render: Callable[..., List[Path]], target: str, display_name: str) -> Callable[[List[str] | None], int]:
    """``main(argv)``: render the production sheet into ``--out-dir``."""
    def main(argv: List[str] | None = None) -> int:
        parser = argparse.ArgumentParser(description=f"Render the {display_name} spritesheet (CharGen).")
        parser.add_argument("--out-dir", type=Path, default=Path(__file__).resolve().parents[2] / "generated" / target)
        args = parser.parse_args(argv)
        for path in render(args.out_dir):
            print(path)
        return 0
    return main
