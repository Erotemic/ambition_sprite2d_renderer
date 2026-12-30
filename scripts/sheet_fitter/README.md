# The sheet fitter

Bob v2 (`targets/characters/_bob_v2/`) was measured from `turnaround.webp` with these tools.

`sheetfit.py` turns a clean character sheet into named parts with few points (it needs OpenCV):

1. `trace(sheet, box, origin)` proposes the pieces: each area inside the ink is one simple shape.
2. `draw(pieces, view, numbers=True)` makes a picture with a number on each piece. A reviewer that can see looks at it.
3. The reviewer writes edits, one on each line, from coarse to fine: `merge`, `under`, `close`, `simplify`, `point`. See `apply`.
4. `draw(..., points=("vest",))` shows the numbers of the points of a part, for the fine edits.

`bob_quarter.edits` is an example. Keep the edits, not only the result: they say what was decided, and they run again on a new trace.

`ask_sheet.py` asks the sheet about one part (its outline, or its width along a limb). Use the numbers in the drawing code, which stays the source.

After you publish a character, use the exploded view to examine its layers, covered shapes and joints:
`scripts/dev/cast_parts.py` in the Ambition repository (guide: `docs/tools/generated-visual-tools.md`).
