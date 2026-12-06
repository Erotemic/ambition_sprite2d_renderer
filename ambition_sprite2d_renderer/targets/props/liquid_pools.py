"""Pool skins for existing DamageVolumes, using the terrain liquid painter."""
from pathlib import Path

from ...authoring.sheet_build import build_sheet
from ...terrain import liquid_hazards as art, liquid_motion as lm
from ...terrain.skins import PX_PER_UNIT

DEPTHS = (16, 32, 64)


def target(material, depth):
    name = f'liquid_pool_{material}_{depth}'
    size = (lm.PERIOD * PX_PER_UNIT, depth * PX_PER_UNIT)
    def render(out_dir: str | Path, **opts):
        del opts
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        outputs = build_sheet(target=name, rows=[('idle', lm.FRAMES, 100)],
                              render_fn=lambda row,i,n: art.pool(material,i,depth),
                              out_dir=out_dir, frame_size=size, auto_crop=False,
                              trim=False)
        return [outputs[k] for k in ('canonical','canonical_transparent',
                                    'spritesheet','yaml','ron','actor','preview')]
    return {'render': render}


TARGETS = {f'liquid_pool_{m}_{d}': target(m,d)
           for m in art.LOOKS for d in DEPTHS}
