"""Dimension-neutral material presets and publication bindings for interiors."""
from dataclasses import replace
from functools import partial

from .architecture_cards import IVORY, LIMESTONE, SLATE, TIMBER
from .interior_landscape import InteriorStyle, ceiling, furnishings, wall, window_wall

BOOKS=((112,66,62),(76,102,94),(77,85,113),(154,115,69),(126,103,79),(91,113,128))
DOMESTIC=InteriorStyle(TIMBER,(182,169,144),(124,91,67),(172,135,99),(81,59,49),
                       (109,113,109),(167,176,170),(100,129,111),(224,210,179),(181,142,82),BOOKS)
ACADEMIC=InteriorStyle(LIMESTONE,(176,174,156),(106,79,61),(151,114,81),(64,49,43),
                       (100,111,113),(155,165,161),(128,93,82),(219,210,182),(181,143,87),BOOKS)
CIVIC=InteriorStyle(IVORY,(184,196,195),(112,122,122),(155,165,158),(75,89,95),
                    (136,155,161),(194,211,209),(77,111,137),(218,223,209),(186,157,104),BOOKS)
WORKSHOP=InteriorStyle(SLATE,(153,149,134),(113,91,69),(161,137,101),(77,63,50),
                       (91,114,119),(162,185,180),(92,124,113),(209,202,173),(170,137,83),BOOKS)

CABINET=replace(CIVIC,metal=(88,110,122),metal_light=(157,180,181),
                stone=replace(CIVIC.stone,shade=(51,70,82),mortar=(77,96,108)))
VAULT=replace(ACADEMIC,stone=replace(ACADEMIC.stone,body=(158,151,133),
              light=(205,195,166),shade=(118,114,105),mortar=(132,127,114)))

interior_plaster_wall=partial(wall,p=DOMESTIC,kind='plaster')
interior_wainscot_wall=partial(wall,p=ACADEMIC,kind='wainscot')
interior_ashlar_wall=partial(wall,p=ACADEMIC,kind='ashlar')
interior_enamel_wall=partial(wall,p=CIVIC,kind='enamel')
interior_sash_windows=partial(window_wall,p=DOMESTIC,style='sash',bays=5)
interior_lancet_windows=partial(window_wall,p=ACADEMIC,style='lancet',bays=5)
interior_timber_ceiling=partial(ceiling,p=WORKSHOP,vaulted=False,bays=4)
interior_vaulted_bays=partial(ceiling,p=VAULT,vaulted=True,bays=5)
interior_bookcases=partial(furnishings,p=ACADEMIC,kind='books',count=5)
interior_reading_desks=partial(furnishings,p=ACADEMIC,kind='reading',count=4)
interior_residential_furnishings=partial(furnishings,p=DOMESTIC,kind='residential',count=4)
interior_workbenches=partial(furnishings,p=WORKSHOP,kind='workshop',count=4)
interior_cabinet_banks=partial(furnishings,p=CABINET,kind='cabinets',count=5)
interior_waiting_benches=partial(furnishings,p=CIVIC,kind='waiting',count=4)
