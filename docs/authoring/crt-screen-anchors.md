# CRT screen anchors

`household_crt_tv`, `household_crt_tv_left` and `household_crt_tv_front` use one cabinet and one screen definition. The front view has a 4:3 picture area. The two angled views project that area onto the cabinet front. The normal prop is switched off.

The idle frame in each published `*_spritesheet.ron` has these anchors in logical frame pixels, with +x right and +y down:

| Anchor | Video UV |
|---|---|
| `screen_tl` | (0, 0) |
| `screen_tr` | (1, 0) |
| `screen_br` | (1, 1) |
| `screen_bl` | (0, 1) |
| `screen_center` | (0.5, 0.5) |

Use the four corners to map video UVs to the rendered prop's logical frame. Apply the same frame-to-world transform as the prop, including its feet anchor, scale, and orientation. The corners define the bounding parallelogram, not the visible glass corners. Clip the picture to the polygon `screen_clip_00` through `screen_clip_39`, in numeric order, and close the polygon. This is the same curve the authoring code uses to draw the dark glass. For a shader, the curve is a superellipse in UV: `abs(2*u-1)^3.6 + abs(2*v-1)^3.6 <= 1`; the polygon is the exact sampled authoring boundary. Use a small edge feather for antialiasing. The video is not mirrored for the independently authored left-facing prop.

The anchors already include the common sheet crop. Do not use packed page coordinates (`rect.x`, `rect.y`) as prop-local coordinates. The packed frame's `off` restores the trimmed texture to its logical frame; it must not be added a second time to these anchors. Use the same logical-frame conversion as the prop renderer. Video textures can be ordinary 4:3 images; any scanline, curvature distortion, or reflection shader is optional.

The art contains no program footage. The engine still needs a world-space video texture and a screen draw pass or equivalent material in both renderers. The haunted version uses a separate phosphor part for its ghost face and is not a broadcast prop. The current screen contract applies to the three static props; animated enemy broadcast anchors are not exported.
