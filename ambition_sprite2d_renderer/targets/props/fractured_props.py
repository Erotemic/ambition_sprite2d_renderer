"""Draw the intact crate and mine seam."""

from random import Random

from PIL import Image

from ...authoring.sheet_build import build_sheet
from ...core.draw import blending_draw

CRATE_SIZE = (128, 128)
SEAM_SIZE = (96, 224)

def crate():
    image = Image.new("RGBA", CRATE_SIZE)
    draw = blending_draw(image)
    rng = Random(915)
    draw.polygon([(4, 5), (123, 3), (126, 122), (4, 125)], fill="#302018")
    for x, face in zip((11, 36, 62, 88), ("#8e542e", "#a36538", "#93562d", "#aa6839")):
        draw.rectangle((x, 8, x + 24, 120), fill=face)
        draw.line((x + 1, 9, x + 1, 119), fill="#d69351", width=2)
        draw.line((x + 23, 9, x + 23, 120), fill="#53301f", width=2)
        for _ in range(23):
            gx, gy = rng.randrange(x + 4, x + 22), rng.randrange(12, 105)
            length = rng.randrange(4, 24)
            draw.line([(gx, gy), (gx - 1, gy + length // 2), (gx, gy + length)],
                      fill=rng.choice(("#bf8047", "#74452a", "#cd8d50")))
    for x, y in ((47, 45), (78, 92), (95, 27)):
        draw.ellipse((x - 6, y - 11, x + 6, y + 11), outline="#724326", width=2)
        draw.ellipse((x - 2, y - 5, x + 2, y + 5), fill="#714022")
    draw.polygon([(8, 108), (99, 9), (122, 10), (111, 23), (24, 119), (7, 122)],
                 fill="#bd7b44")
    draw.line([(9, 106), (99, 9)], fill="#e3a160", width=3)
    draw.line([(23, 119), (120, 12)], fill="#603720", width=4)
    for offset in (5, 8, 12):
        draw.line([(20 + offset, 108), (96 + offset, 22)], fill="#956037")
    for top in (5, 107):
        draw.polygon([(5, top + 1), (123, top), (123, top + 13), (6, top + 15)],
                     fill="#b87945", outline="#583623", width=2)
        draw.line((8, top + 2, 119, top + 1), fill="#e1a26a", width=2)
        for x in (15, 114):
            draw.ellipse((x - 3, top + 5, x + 4, top + 12), fill="#493b33")
            draw.point((x, top + 6), fill="#d2b897")
    return image


def seam():
    """Draw slate beds along the mineral seam."""
    image = Image.new("RGBA", SEAM_SIZE, "#3d4b52")
    draw = blending_draw(image)
    rng = Random(624)
    # Broad, irregular beds of slate with smaller overlapping cleavage faces.
    beds = []
    for y in range(-36, 260, 28):
        pts = [(x, y-x//4+rng.randrange(-7,8)) for x in range(-12,109,15)]
        beds.append(pts)
    palette = ("#52646b", "#43575f", "#59666d", "#484e5c", "#53636a")
    for j,(top,bottom) in enumerate(zip(beds,beds[1:])):
        draw.polygon(top+list(reversed(bottom)), fill=palette[j%len(palette)])
        for k in range(len(top)-1):
            a,b=top[k:k+2]; d,e=bottom[k:k+2]
            if rng.random()<.82:
                t=rng.uniform(.28,.76)
                v=(int(a[0]+(d[0]-a[0])*t)+rng.randrange(-4,5),
                   int(a[1]+(d[1]-a[1])*t))
                w=(b[0]+rng.randrange(-4,5),int(b[1]+(e[1]-b[1])*rng.uniform(.48,.95)))
                draw.polygon([a,b,w,v],fill=rng.choice(("#63737a","#52646b","#596b71","#48595f")))
                draw.line([v,w],fill="#415158",width=1)
                if rng.random()<.55:
                    draw.line([a,v],fill="#78898a",width=1)
        draw.line(top,fill="#34444b",width=2)
        draw.line([(x,y-2) for x,y in top],fill="#718188",width=1)
    # Primary fault follows the same rough path as the existing break lines.
    # Its wall thickness varies at the stress points, not a uniform stroke.
    groove=[(68,-1),(58,11),(51,22),(53,34),(47,47),(41,58),
            (33,64),(36,76),(43,90),(50,97),(58,106),(63,118),
            (67,132),(59,142),(54,149),(56,161),(63,172),
            (58,181),(51,186),(55,200),(66,223)]
    widths=[4,3,5,2,6,3,5,2,4,3,6,2,5,3,6,2,4,3,5,3,5]
    left=[(x-w,y) for (x,y),w in zip(groove,widths)]
    right=[(x+w+2,y) for (x,y),w in zip(groove,widths)]
    draw.polygon(left+right[::-1],fill="#28363f")
    draw.line(right,fill="#879496",width=2)
    draw.line([(x+2,y) for x,y in left],fill="#465a63",width=2)
    branches=(
        [(47,47),(32,51),(27,54),(22,66),(14,73),(0,75)],
        [(58,106),(67,109),(74,108),(85,99),(96,92)],
        [(54,149),(42,151),(27,153),(20,164),(13,172),(0,166)],
        [(63,172),(78,177),(87,187),(96,186)],
        [(36,76),(27,85),(23,99),(14,104)],
    )
    for branch in branches:
        draw.line([(x,y+1) for x,y in branch],fill="#74878a",width=2)
        draw.line(branch,fill="#293940",width=2)
    # Silvery deposits follow the fault; small angular crystals emerge from
    # the darker matrix rather than floating on top of the intact wall.
    for indices in ((1,2,3),(5,6,7),(9,10,11),(12,13,14),(16,17,18),(19,20)):
        pts=[groove[i] for i in indices]
        draw.line(pts,fill="#75999d",width=2)
        draw.line([(x-1,y) for x,y in pts],fill="#b1c2c0",width=1)
    for x,y,dx,dy,w in ((50,42,7,-11,4),(34,66,-7,-8,4),
                         (62,121,8,-8,4),(56,152,-8,-9,4),
                         (57,199,6,-12,5),(44,89,-6,-7,3),
                         (59,106,8,-5,3),(63,171,-7,-9,3)):
        tip=(x+dx,y+dy)
        p=(x-w,y+2); q=(x+w,y+2)
        mid=(tip[0]+w*.45,tip[1]+3)
        draw.polygon([p,(tip[0]-w*.5,tip[1]+2),tip,mid,q],fill="#314e5b")
        draw.polygon([p,(tip[0]-w*.5,tip[1]+2),tip,(x,y+2)],fill="#86bfc1")
        draw.polygon([tip,mid,q,(x,y+2)],fill="#4d7e8d")
        draw.line([tip,(x,y+1)],fill="#cae3dc",width=1)
    return image


def recipe(name, size, intact):
    def render(out_dir, **_):
        outputs = build_sheet(
            target=name, rows=[("idle", 1, 400)],
            render_fn=lambda *_: intact(), out_dir=out_dir, frame_size=size,
            auto_crop=False, trim=True,
        )
        return [outputs[key] for key in (
            "canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "preview",
        )]

    return {"render": render}


TARGETS = {
    "breakable_wood_crate": recipe("breakable_wood_crate", CRATE_SIZE, crate),
    "mine_seam_wall": recipe("mine_seam_wall", SEAM_SIZE, seam),
}
