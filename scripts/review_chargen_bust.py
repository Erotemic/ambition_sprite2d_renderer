"""Review adult chest, shoulder and garment geometry at a common scale.

Run with the sprite renderer on PYTHONPATH. CairoSVG is only needed for this
optional review; no game assets are published.
"""
from __future__ import annotations

import argparse
import io
from dataclasses import replace
from pathlib import Path

import cairosvg
from PIL import Image, ImageDraw, ImageFont

from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.geometry import VIEWS
from ambition_sprite2d_renderer.chargen.rig import CELL_W, GROUND, UNIT, view_svg
from ambition_sprite2d_renderer.chargen.spec import generate


def base_spec():
    return generate('average_female', 13, {
        'family': 'cast',
        'body': dict(height_cm=166., head=.16, shoulders=1., chest=1.,
                     waist=.96, hips=1., belly=0., legs=1., arms=1., limbs=1.,
                     neck=1., age=.3, bust_profile='natural'),
        'hair': dict(style='bun', facial='none'),
        'outfit': dict(top='tshirt', top_fit='fitted', neckline='crew',
                       sleeves='short', tucked=True, outer='none',
                       bottom='trousers', fit='regular', accessories=[],
                       hat='none', gloves='none', top_color='#839c9f',
                       bottom_color='#44484a', shoes='boots'),
    })


def review_font(size, bold=False):
    try:
        return ImageFont.truetype('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf', size)
    except OSError:
        return ImageFont.load_default()


def sheet(out, name, title, subtitle, rows, crop_box):
    """Rows contain labels and three fixed-scale RGBA renders."""
    cw, ch, left = 290, 270, 200
    width, height = left + cw*3 + 12, 100 + ch*len(rows) + 10
    im = Image.new('RGB', (width,height), '#e0e2e5')
    d = ImageDraw.Draw(im)
    d.text((20,12), title, fill='#25282d', font=review_font(23,True))
    d.text((20,43), subtitle, fill='#4c535a', font=review_font(15))
    for i,view in enumerate(VIEWS[:3]):
        d.text((left+i*cw+12,75), view.label, fill='#40454c', font=review_font(16))
    for j,(label,ims) in enumerate(rows):
        y=100+j*ch
        d.line((18,y,width-18,y),fill='#c9cdd2',width=1)
        d.multiline_text((18,y+12),label,fill='#30343b',font=review_font(16),spacing=5)
        for i,source in enumerate(ims):
            cell=source.crop(crop_box)
            cell.thumbnail((cw-12,ch-16),Image.Resampling.LANCZOS)
            im.paste(cell,(left+i*cw+(cw-cell.width)//2,y+7),cell)
    im.save(out/name)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('outdir',type=Path)
    parser.add_argument('--quick',action='store_true',help='only render the .44 and .55 T-shirt rows')
    args=parser.parse_args()
    out=args.outdir;out.mkdir(parents=True,exist_ok=True)
    base=base_spec()
    fig=build(base)
    scale=800/CELL_W
    x=int(CELL_W/2*scale)
    y0=int((GROUND+UNIT*(fig.y_nb-4))*scale)
    y1=int((GROUND+UNIT*(fig.y_belt+15))*scale)
    crop_box=(x-235,y0,x+235,y1)
    def render(top,outer,fit,amount,profile,height=.29,lift=0.):
        spec=replace(base, body=replace(base.body,bust=amount,bust_profile=profile,
                                        bust_height=height,bust_lift=lift),
                     outfit=replace(base.outfit,top=top,top_fit=fit,outer=outer,
                                    outer_cut='workwear',neckline='collar' if top=='shirt' else 'crew',
                                    sleeves='rolled' if top=='shirt' else 'short',
                                    outer_color='#b08d5f',outer_open=True,outer_length='knee'))
        images=[]
        for view in VIEWS[:3]:
            suffix='' if height==.29 and lift==0. else f'_h{height:g}_l{lift:g}'
            path=out/f'{top}_{outer}_{profile}_{amount}{suffix}_{view.key}.png'
            if path.exists():
                # Do not reuse an old render in a directory: source may change.
                path.unlink()
            svg=view_svg(spec,view)
            im=Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode(),output_width=800))).convert('RGBA')
            im.save(path);images.append(im)
        print(fit,outer,profile,amount,height,lift,flush=True)
        return images
    cases=[('Classic .55',.55,'classic'),('Natural 0',0.,'natural'),
           ('Natural .30',.30,'natural'),('Natural .44',.44,'natural'),
           ('Natural .55',.55,'natural'),('Natural 1.0',1.,'natural')]
    garments=[('fitted','tshirt','none'),('regular','shirt','none'),('regular','shirt','coat')]
    if args.quick:
        garments=garments[:1];cases=cases[3:5]
    for fit,top,outer in garments:
        rows=[(label,render(top,outer,fit,amount,profile)) for label,amount,profile in cases]
        sheet(out,f'{top}_{outer}_study.png',f'Generic adult female / {fit} {top}'+(' + coat' if outer=='coat' else ''),
              'Fixed body dimensions | revised upper torso | default height .29, lift 0',rows,crop_box)
    if not args.quick:
        rows=[]
        for height,lift in ((.25,.25),(.29,0.),(.29,-.5),(.29,-1.0)):
            label=f'Height {height:.2f}\nLift {lift:g}'
            rows.append((label,render('tshirt','none','fitted',.55,'natural',height,lift)))
        sheet(out,'placement_and_lift.png','Bust placement and support','Same .55 depth and width | fixed skeleton and shirt fit',rows,crop_box)


if __name__=='__main__':
    main()
