# Bob and his multi-tool

Bob v2 is a clean base drawing. His tools are layers on it. The code is in
`ambition_sprite2d_renderer/targets/characters/_bob_v2/`.

- `drawing.py`: his body in four views. `Shape` has the measures, `VIEWS` has the
  landmarks and `Face` has the expressions.
- `items.py`: the multi-tool. It is one red handle that he wears on his belt.
  Each tool is drawn on that handle, along +x from his near fist.
- `rig.py`: a `Pose` gives the place of each joint. The feet of a `stance` stay
  on the floor when the hips move.
- `moves.py`: the key poses of his strikes. `TOOL` says which tool a move uses.
  `HITS` says when it hits, and must agree with `movesets/bob.ron`.
- `parts.py`: the order of the layers. It is one rule for all poses: the far arm
  is behind him, the near arm is in front of him.

## To add a tool

1. Write a function in `items.py` that draws it from the shaft to about
   `WRENCH` units from the end of the handle. End with `handle(p, 6 - tail)`.
2. Add it to `LONG`. A tool forms out of light without more code.
3. Name it in `TOOL` for a move. The hit shape uses `HULL["long"]`, so a longer
   tool needs its own outline.

He holds one tool at a time. `tests/test_bob_v2.py` checks this, his grip, his
feet, the order of the layers and the side on which each move hits.
