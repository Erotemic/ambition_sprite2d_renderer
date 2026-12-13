"""Large flat environmental masks and freely stackable Noodle scenery."""
from functools import partial
from ._incidental_prop_art import targets
from ._noodle_flat_art import flat_art, cavern, curtain, water_bank, lasagna, archway, hanging_tangle, root_fringe, recess, buttress, willow, hanging_bough, cavern_overhang, foam_crest, soda_bubble_cluster

GROUPS = (
    ('span_arch',(320,196),archway,'food','middle'),
    ('cavern_rear_wall',(640,420),partial(cavern,kind='rear'),'stone','backdrop'),
    ('cavern_ceiling',(640,220),partial(cavern,kind='ceiling'),'stone','backdrop'),
    ('curtain_rear',(480,300),partial(curtain,role='rear'),'food','backdrop'),
    ('curtain_front',(480,300),partial(curtain,role='near'),'food','foreground'),
    ('soda_bank_rear',(640,240),partial(water_bank,front=False),'food','backdrop'),
    ('soda_bank_front',(640,160),partial(water_bank,front=True),'food','foreground'),
    ('lasagna_bank',(480,256),partial(lasagna,kind='bank',seed=63),'food','middle'),
    ('lasagna_bank_variant',(480,256),partial(lasagna,kind='bank',seed=79),'food','middle'),
    ('hanging_tangle',(224,290),hanging_tangle,'food','foreground'),
    ('root_fringe',(320,128),root_fringe,'food','foreground'),
    ('cavern_recess',(440,310),recess,'stone','backdrop'),
    ('cavern_buttress',(240,440),buttress,'stone','backdrop'),
    ('willow_slender',(248,216),partial(willow,variant='slender'),'food','middle'),
    ('willow_broad',(248,216),partial(willow,variant='broad'),'food','middle'),
    ('hanging_bough',(224,216),hanging_bough,'food','foreground'),
    ('cavern_overhang',(560,220),cavern_overhang,'stone','backdrop'),
    ('lasagna_broken_bank',(480,256),partial(lasagna,kind='broken_bank',seed=891),'food','middle'),
    ('lasagna_overhanging_bank',(480,256),partial(lasagna,kind='overhanging_bank',seed=426),'food','middle'),
    ('soda_foam_crest',(640,160),foam_crest,'food','foreground'),
    ('soda_bubble_cluster',(144,160),soda_bubble_cluster,'food','middle'),
)
ART = {'noodle_flat_'+name:flat_art(size,draw,material) for name,size,draw,material,role in GROUPS}
ROLES = {'noodle_flat_'+name:role for name,size,draw,material,role in GROUPS}
TARGETS = targets(ART)
