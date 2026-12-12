"""Curated appearances for the large fantasy humanoid family.

Use dataclasses.replace on these immutable values to make a named individual.
Sample an individual from one profile to retain its species and equipment;
or sample an archetype to select a coherent authored appearance bundle first.
"""
from dataclasses import dataclass, replace
import random

from ._brute_humanoid import Body, BruteSpec, Face, Horn, Material, Motion, Outfit, Skin

BLUE = Skin('#637eaa','#97b5d8','#42577d','#4e658b','#7894bc','#718eb8',
            '#405476','#35486c','#344465','#444965')
GREEN = Skin('#7d9251','#b0bd77','#4d6339','#617443','#8c9f62','#899e5d',
             '#52653b','#425332','#414f32','#4c4d36')
ASH = Skin('#8c8b83','#c0bcb0','#5d5e59','#70736f','#989e97','#a3a298',
           '#666762','#51534f','#4f524e','#55514b')
OCHRE = Skin('#b48657','#dfb47e','#765539','#926c46','#c39b68','#c39762',
             '#79583d','#60492f','#624930','#654b3b')
TEAL = Skin('#638d78','#9fbc92','#405d54','#4d7367','#82a68d','#749e85',
            '#435e52','#3e574e','#3d554e','#434e46')
WHITE_HAIR = Material('#c5c0b1','#f1ebd5','#8b8580')
BROWN_HAIR = Material('#4b372b','#87674b','#332922')
DARK_HORN = Material('#695449','#bba08b','#40332e')
INDIGO = Material('#475e82','#8ea1c4','#334563')
EARTH = Material('#856c4f','#b6a079','#574635')
LEATHER = Material('#856040','#b18a5e','#574330')
MOSS = Material('#697247','#a1a76a','#414932')
OXBLOOD = Material('#904e43','#c5806c','#60352e')
FUR = Material('#6f5140','#a98b69','#46352e')
PALE_FUR = Material('#8c8274','#c3b6a0','#5e554b')
COARSE_HAIR = Material('#474842','#858278','#30352f')
CAVE_SKIN = Skin('#7f8174','#afb2a2','#53574f','#61665c','#92978a','#8d9280',
                 '#52584f','#454c45','#474d46','#52504a')
GIANT_SKIN = Skin('#bb8466','#d5a081','#98644f','#946451','#b67f63','#cb9474',
                  '#795046','#795046','#66463d','#e1c6a2')
BRIDGE_SKIN = Skin('#7c8968','#a9b18a','#596d59','#5b6a57','#86957a','#a1a886',
                   '#495c51','#495c51','#414f46','#c1b798')
SHEEPSKIN = Material('#b4a48b','#d7c8ad','#857662')
BOG_SKIN = Skin('#64805b','#a0b38a','#3d5c41','#4c674a','#819b70','#779466',
                '#405f43','#374e38','#3c5039','#484e39')

ONI = BruteSpec('oni_gatekeeper','Oni Gatekeeper',
    description='A broad red oni with ivory horns, tusks, wild hair, tiger cloth, prayer beads, rope belt and kanabo.',
    gameplay_description='A heavy club wielder. May be a town resident or a hostile guard. Raises the club, strikes, then recovers.',
    club_startup_frames=12, motion=Motion(strike_turn=.9), contact_frames=(14,17))
ONI_BLUE = replace(ONI,name='oni_blue',display='Blue Oni',skin=BLUE,hair=WHITE_HAIR,
    body=Body(width=.94,depth=.95,head_width=.92,arm_bulk=.96,leg_bulk=.96),
    face=Face(left_horn=None,right_horn=None,center_horn=Horn(1.10,.90,-.42,'brow'),
              left_tusk=.74,right_tusk=.74,beard=False),
    sash=OXBLOOD,outfit=Outfit(sash_side=-1,beads=False,stripe_positions=(.15,.40,.68,.88)),
    equipment='none', club_startup_frames=0, unarmed_strike='low_punch', motion=Motion(), contact_frames=(12,14),
    gameplay_description='Bends the knees and drives a low punch.',
    description='A blue, white-haired oni with a single central horn and no carried weapon.')
ONI_GREEN = replace(ONI,name='oni_green',display='Green Oni',skin=GREEN,horn=DARK_HORN,
    body=Body(width=1.17,depth=1.12,torso_height=1.03,arm_bulk=1.16,leg_bulk=1.08,hand_breadth=1.08),
    face=Face(left_horn=Horn(.30,.8,.15,'temple'),right_horn=Horn(1.22,1.,.15,'temple'),left_tusk=.42),
    sash=INDIGO,hide=EARTH,outfit=Outfit(beads=False,earrings=False,stripe_positions=(.12,.35,.60,.85)),
    description='A broad green oni with asymmetrical temple horns, including a shortened left horn.',
    club_startup_frames=9, contact_frames=(11,13))

OGRE = BruteSpec('ogre','Ogre','ogre',skin=OCHRE,hair=BROWN_HAIR,cloth=EARTH,hide=LEATHER,sash=MOSS,
    body=Body(width=1.12,depth=1.24,torso_height=1.12,arm_bulk=1.13,leg_length=.96,leg_bulk=1.17,
              hand_breadth=1.08,head_width=1.10,stoop=5,head_drop=6),
    face=Face(left_horn=None,right_horn=None,left_tusk=.9,right_tusk=.85,ear_length=.84,nose_length=1.12,hair_style='bald',beard=True,ear_form='round',nose_form='flat'),
    outfit=Outfit(sash_width=0,beads=False,earrings=False,stripe_positions=(),belt='leather',wraps=False,barefoot=True,waist_style='apron'),
    equipment='club',carry='shoulder',description='A barrel-bodied, bald traditional ogre with a leather wrap and plain hardwood club.')

# Generated alternatives to the separately authored cyclops and troll.
# Distinct target IDs preserve the original dedicated modules and their
# richer expression and combat tracks. These are not parity migrations.
CYCLOPS = BruteSpec('cyclops_brute','Cyclops (Brute Family)','cyclops',skin=GIANT_SKIN,hair=BROWN_HAIR,cloth=EARTH,hide=OXBLOOD,sash=OXBLOOD,mantle=SHEEPSKIN,
    body=Body(width=1.30,depth=1.28,torso_height=1.10,arm_length=1.10,arm_bulk=1.20,
              upper_arm_bulk=1.12,forearm_bulk=1.06,leg_length=1.19,leg_bulk=1.16,
              head_width=1.03,head_height=.87,hand_breadth=1.13,foot_width=1.15,stance_width=1.10,torso_form='massive',foot_form='heavy',limb_form='muscular'),
    face=Face(eyes=1,left_horn=None,right_horn=None,left_tusk=0,right_tusk=0,ear_length=.75,
              nose_length=.86,hair_style='cropped',beard=True,skull='giant',nose_form='flat',ear_form='round',eye_scale=.96,brow_style='hair'),
    outfit=Outfit(sash_width=0,beads=False,earrings=False,stripe_positions=(),belt='leather',wraps=True,
                  barefoot=True,waist_style='patchwork',mantle=True,bare_thighs=True,pendant=True),
    equipment='stone_club',carry='low',motion=Motion(stride=.92,lift=.78,stance=.76,bob=.82,swing=.72,relaxed_curl=.16),
    description='A massive one-eyed giant with a fur mantle, patched leather kilt, bandaged limbs and a lashed stone club.')

TROLL = BruteSpec('troll_brute','Troll (Brute Family)','troll',skin=BRIDGE_SKIN,hair=COARSE_HAIR,cloth=EARTH,hide=LEATHER,sash=LEATHER,
    body=Body(width=1.00,depth=1.21,torso_height=1.15,arm_length=1.35,upper_arm_length=.94,forearm_length=1.14,
              arm_bulk=1.04,upper_arm_bulk=.92,forearm_bulk=1.30,leg_length=1.02,leg_bulk=.90,thigh_bulk=1.12,calf_bulk=.93,
              hand_breadth=1.25,hand_size=1.15,finger_length=1.12,foot_width=1.22,head_width=.96,
              head_height=.92,stoop=15,head_forward=16,head_drop=16,stance_width=1.16,torso_form='arched',foot_form='clawed',limb_form='craggy'),
    face=Face(left_horn=None,right_horn=None,left_tusk=.93,right_tusk=.74,ear_length=1.25,
              nose_length=1.06,hair_style='cropped',beard=False,skull='craggy',nose_form='hooked',
              eye_scale=.91,surface='weathered',brow_style='hair'),
    outfit=Outfit(sash_width=0,beads=False,earrings=False,stripe_positions=(),belt='leather',wraps=False,barefoot=True,waist_style='ragged',bare_thighs=True,pendant=True),
    equipment='none',motion=Motion(stride=1.15,lift=.72,stance=.74,bob=1.42,swing=1.45,hang=2.,relaxed_curl=.27),
    description='A craggy bridge troll with hunched shoulders, long forearms, heavy hands, a hooked nose, coarse hair and ragged hide.')

ORC = BruteSpec('orc','Orc','orc',skin=GREEN,hair=BROWN_HAIR,cloth=OXBLOOD,hide=LEATHER,sash=MOSS,
    body=Body(width=.84,depth=.76,torso_height=.90,arm_length=.87,arm_bulk=.78,leg_length=1.04,
              leg_bulk=.80,hand_breadth=.90,hand_size=.90,foot_width=.90,head_width=.83,head_height=.90),
    face=Face(left_horn=None,right_horn=None,left_tusk=.76,right_tusk=.76,ear_length=1.26,
              nose_length=.83,hair_style='mohawk',beard=False),
    outfit=Outfit(sash_width=.80,sash_side=-1,beads=False,earrings=False,stripe_positions=(),belt='leather',wraps=True),
    equipment='club',carry='ready',mass='Medium',description='A leaner, pointed-eared green orc with an underbite, short hair, leather and a hardwood club.')

PRESETS=(
    ONI, ONI_BLUE, ONI_GREEN, replace(OGRE, club_startup_frames=12),
    replace(CYCLOPS, club_startup_frames=13, motion=replace(CYCLOPS.motion, strike_turn=.9),
            contact_frames=(16,20), gameplay_description='Lifts the stone club and drops its head in front.'),
    replace(TROLL, unarmed_strike='rake', motion=replace(TROLL.motion, strike_turn=.75), contact_frames=(15,18),
            gameplay_description='Pulls one hand back and rakes forward with its long arm.'),
    replace(ORC, club_startup_frames=7),
)


CYCLOPS_HIGHLAND = replace(CYCLOPS,name='cyclops_highland',display='Highland Cyclops',skin=ASH,
    hair=WHITE_HAIR,mantle=PALE_FUR,hide=MOSS,cloth=EARTH,carry='shoulder',
    body=replace(CYCLOPS.body,width=1.43,depth=1.36,torso_height=1.04,leg_length=1.04,head_width=1.05,
                 arm_bulk=1.29,stance_width=1.13),
    face=replace(CYCLOPS.face,hair_style='cropped',beard=True,eye_scale=.85,nose_length=1.15),
    description='A stockier weathered highland giant, carrying a stone club low.')
CYCLOPS_SHEPHERD = replace(CYCLOPS,name='cyclops_shepherd',display='Cyclops Shepherd',skin=OCHRE,
    hair=BROWN_HAIR,cloth=MOSS,hide=EARTH,equipment='none',
    body=replace(CYCLOPS.body,width=1.08,depth=1.02,torso_height=1.03,leg_length=1.30,arm_bulk=.96,
                 upper_arm_bulk=.93,forearm_bulk=.95,head_width=.88,head_height=1.0,hand_breadth=.98),
    face=replace(CYCLOPS.face,hair_style='shaggy',beard=True,surface='smooth',eye_scale=1.02),
    outfit=replace(CYCLOPS.outfit,mantle=False,wraps=False,waist_style='tunic',torso_cover='tunic',bare_thighs=False),
    motion=Motion(stride=1.08,lift=1.0,stance=.68,bob=1.03,swing=1.0),
    description='A rangy, shaggy-haired one-eyed shepherd in a draped tunic.')
TROLL_CAVE = replace(TROLL,name='troll_cave',display='Cave Troll',skin=ASH,hair=BROWN_HAIR,
    body=replace(TROLL.body,width=1.26,depth=1.35,leg_length=.89,arm_length=1.31,arm_bulk=1.17,
                 forearm_bulk=1.29,head_width=1.03,head_height=.93,stoop=17,head_forward=12,head_drop=18),
    face=replace(TROLL.face,hair_style='cropped',beard=True,ear_length=.80,nose_form='bulb',nose_length=1.04,
                 left_tusk=1.12,right_tusk=.60),
    outfit=replace(TROLL.outfit,waist_style='patchwork',belt='leather'),equipment='club',carry='trailing',
    motion=Motion(stride=.88,lift=.60,stance=.78,bob=1.05,swing=.8,hang=5.,strike_angles=(-20.,-29.,-40.),strike_lift=12.),
    description='A stocky, broad-handed cave troll carrying a hardwood cudgel behind the body.')
TROLL_BOG = replace(TROLL,name='troll_bog',display='Bog Troll',skin=BOG_SKIN,hair=WHITE_HAIR,hide=MOSS,
    body=replace(TROLL.body,width=.83,depth=1.05,torso_height=1.17,leg_length=1.20,arm_length=1.43,
                 arm_bulk=.84,upper_arm_bulk=.85,forearm_bulk=1.18,hand_size=1.12,head_width=.86,head_height=1.08,
                 head_forward=20,head_drop=25,stoop=24),
    face=replace(TROLL.face,left_tusk=.48,right_tusk=.88,ear_length=1.40,nose_length=1.28,hair_style='shaggy'),
    outfit=replace(TROLL.outfit,waist_style='ragged'),
    motion=Motion(stride=1.20,lift=1.04,stance=.70,bob=1.35,swing=1.58,hang=5.),
    description='A taller, lankier bog troll with long fingers, pale coarse hair and greenish skin.')
ORC_VETERAN = replace(ORC,name='orc_veteran',display='Orc Veteran',skin=ASH,hair=BROWN_HAIR,
    body=replace(ORC.body,width=1.04,depth=.91,arm_bulk=1.05,leg_length=.98,head_width=.94),
    face=replace(ORC.face,skull='craggy',hair_style='cropped',beard=True,left_tusk=.38,right_tusk=.95,
                 nose_form='flat',surface='weathered',ear_length=1.06),
    outfit=replace(ORC.outfit,sash_width=0,mantle=True,waist_style='patchwork'),carry='low',
    description='A thickset veteran orc with an old broken tusk and a worn fur mantle.')
ORC_CIVILIAN = replace(ORC,name='orc_civilian',display='Orc Civilian',skin=GREEN,hair=WHITE_HAIR,
    body=replace(ORC.body,width=.74,depth=.71,torso_height=.86,leg_length=1.12,arm_bulk=.72,head_width=.79),
    face=replace(ORC.face,hair_style='cropped',eye_scale=.96,left_tusk=.40,right_tusk=.44,nose_form='flat'),
    outfit=replace(ORC.outfit,sash_width=0,torso_cover='tunic',waist_style='tunic',wraps=False),equipment='none',
    description='A slender, unarmed town orc wearing a simple tunic.')


@dataclass(frozen=True)
class Archetype:
    """Coherent authored morphology and wardrobe bundles, independently editable."""
    profiles: tuple[BruteSpec, ...]

    def __post_init__(self):
        if not self.profiles or any(p.species != self.profiles[0].species for p in self.profiles):
            raise ValueError('An archetype needs at least one same-species profile')

    def sample(self, seed: int, *, name: str, display: str, profile: str | None = None) -> BruteSpec:
        rng=random.Random(seed)
        if profile is None:
            base=rng.choice(self.profiles)
        else:
            try:
                base=next(p for p in self.profiles if p.name==profile)
            except StopIteration:
                raise ValueError(f'Unknown archetype profile: {profile}') from None
        return sample_appearance(base,rng.getrandbits(64),name=name,display=display)


ARCHETYPES = {
    'oni': Archetype((ONI,ONI_BLUE,ONI_GREEN)),
    'cyclops': Archetype((CYCLOPS,CYCLOPS_HIGHLAND,CYCLOPS_SHEPHERD)),
    'troll': Archetype((TROLL,TROLL_CAVE,TROLL_BOG)),
    'orc': Archetype((ORC,ORC_VETERAN,ORC_CIVILIAN)),
    'ogre': Archetype((OGRE,)),
}


def sample_archetype(species: str, seed: int, *, name: str, display: str, profile: str | None = None) -> BruteSpec:
    return ARCHETYPES[species].sample(seed,name=name,display=display,profile=profile)


def sample_appearance(base: BruteSpec, seed: int, *, name: str, display: str) -> BruteSpec:
    """Generate an individual without changing species or equipment policy."""
    rng=random.Random(seed)
    def jitter(value,amount,lo,hi):
        return min(hi,max(lo,value*rng.uniform(1-amount,1+amount)))
    def horn(h):
        if h is None:
            return None
        return replace(h,length=jitter(h.length,.18,.15,1.5),width=jitter(h.width,.12,.35,1.4),
                       sweep=min(.6,max(-.5,h.sweep+rng.uniform(-.08,.08))))
    f=base.face;b=base.body;o=base.outfit
    face=replace(f,left_horn=horn(f.left_horn),right_horn=horn(f.right_horn),center_horn=horn(f.center_horn),
                 left_tusk=jitter(f.left_tusk,.22,0,1.4),right_tusk=jitter(f.right_tusk,.22,0,1.4),
                 ear_length=jitter(f.ear_length,.13,.3,1.4),nose_length=jitter(f.nose_length,.12,.65,1.5))
    body=replace(b,width=jitter(b.width,.10,.65,1.5),depth=jitter(b.depth,.10,.65,1.5),
                 arm_bulk=jitter(b.arm_bulk,.10,.65,1.5),head_width=jitter(b.head_width,.08,.65,1.5),
                 leg_bulk=jitter(b.leg_bulk,.08,.65,1.5),
                 upper_arm_length=jitter(b.upper_arm_length,.045,.65,1.5),
                 forearm_length=jitter(b.forearm_length,.06,.65,1.5),
                 upper_arm_bulk=jitter(b.upper_arm_bulk,.07,.65,1.5),
                 forearm_bulk=jitter(b.forearm_bulk,.07,.65,1.5),
                 finger_length=jitter(b.finger_length,.06,.65,1.5))
    skin=rng.choice((base.skin,BLUE,GREEN,ASH,OCHRE)) if base.species=='oni' else base.skin
    outfit=replace(o,stripe_positions=tuple(min(.94,max(.06,t+rng.uniform(-.025,.025))) for t in o.stripe_positions))
    return replace(base,name=name,display=display,body=body,face=face,skin=skin,outfit=outfit,
                   description=f'An individual {base.species} with a seeded appearance.')
