"""What the people of history hold, as items of the game.

Each was drawn in the hand of one person (``data/overlays``, the side view).
As an item a person can put it down, hold it low or swing it, and any
character can carry it. The drawings are the same ones, with the ink of this
look. A long thing that a person stands on the floor points up from the fist;
all other things are held level, as they were drawn.

``held.THINGS`` has their drawings, and ``targets/props/history_items.py``
publishes them.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Callable, Dict, Tuple

from .. import overlay
from .drawn import _ink, _line

#: Units of an overlay for one centimetre.
UNIT = 2.5
#: Person: (the hand that it was in, the label). One thing for each: a
#: character of the game holds one.
HELD: Dict[str, Tuple[str, str]] = {
    "adam_smithy": ("near", "Smith's Hammer"), "afonso_i": ("near", "Fly Whisk"), "alice_seeley_harris": ("near", "Box Camera"), "andre_reboucas": ("far", "Plans of a Dock"),
    "antoine_parmen_tater": ("near", "Jewel of a Potato"), "barangaroo": ("near", "Fishing Line"), "baray_engineer": ("near", "Measuring Rod"), "basalt_hauler": ("far", "Basalt Column"), "basket_weaver": ("near", "Half-made Basket"),
    "begum_rokeya": ("near", "Air-car of Ladyland"), "bikini_elder": ("far", "Pandanus Mat"), "boudic_car": ("far", "Chariot Wheel"), "brass_caster": ("near", "Crucible Tongs"),
    "cacica_of_boriken": ("near", "Carved Staff"), "canoe_maker": ("near", "Stone Axe"), "captain_cookbook": ("near", "Cookbook"), "caral_flautist": ("near", "Wing-bone Flute"),
    "castle_guide": ("far", "Guide's Folder"), "catherine_flon": ("near", "First Flag of Haiti"), "cattle_herder": ("far", "Herding Staff"), "cave_painter": ("far", "Stone Lamp"),
    "chestnut_keeper": ("near", "Digging Stick"), "christopher_columbust": ("near", "Upside-down Chart"), "clio": ("near", "Endless Scroll"), "coast_walker": ("far", "Shellfish Stick"),
    "confusius": ("near", "Upside-down Scroll"), "cotton_spinner": ("near", "Spindle"), "dandara": ("far", "Hoe"), "dark_earth_gardener": ("near", "Basket of Charcoal"),
    "denny_denisovan": ("near", "The Famous Finger Bone"), "dentist_of_mehrgarh": ("near", "Bow-drill"), "dr_clovis_first": ("near", "Clovis Point"), "dragao_do_mar": ("near", "Coil of Rope"),
    "drum_caster": ("far", "Bronze Drum"), "enheduanna": ("near", "Tablet of Hymns"), "flame_potter": ("near", "Flame Pot"), "freedom_fighter_poet": ("near", "Transistor Radio"),
    "fu_hao": ("near", "Yue Axe"), "fukuzawa_yukichi": ("near", "Sewn Book"), "general_ludd": ("near", "Great Hammer"), "george_washington_williams": ("far", "A Few Papers"),
    "hammer_deroburt": ("near", "Card Folder"), "hammurabbi": ("near", "Stele of the Laws"), "harbour_master": ("near", "Brass Balance"), "head_sculptor": ("far", "Stone Chisel"),
    "henry_williams": ("far", "Sheaf of Papers"), "herodotoss": ("near", "Scroll of the Giant Ant"), "hojo_tokimune": ("near", "Closed Fan"), "hokusai": ("far", "Sketch of a Wave"),
    "ibn_batootah": ("near", "A Very Long Book"), "ishango_carver": ("near", "Notched Bone"), "isokelekel": ("far", "Wooden Spear"), "iyoba_idia": ("near", "Eben"),
    "jade_carver": ("near", "Nephrite Adze"), "jang_yeongsil": ("near", "Rain Gauge"), "juda": ("near", "Pandanus Hat"), "julius_sneezer": ("near", "Handkerchief"),
    "kandake_can_do": ("far", "Tall Bow"), "karl_marks": ("near", "School Slate"), "katanda_fisher": ("far", "Bone Harpoon"), "katsushika_oi": ("far", "Sketch of a Lantern"),
    "king_sejong": ("near", "Bound Book"), "kooyang_farmer": ("far", "Eel Trap"), "kublai_khant_wait": ("near", "Yuan Banknote"), "kuk_gardener": ("far", "Taro and Bananas"),
    "kusumoto_ine": ("far", "Doctor's Bag"), "lady_six_sky_high": ("far", "Jaguar Shield"), "language_student": ("near", "Placard"), "lapita_potter": ("far", "Lapita Pot"),
    "latte_builder": ("far", "Stone Adze"), "leif_errandson": ("near", "Map of Vinland"), "leizu": ("near", "Bowl with a Silk Thread"), "li_qingzhao": ("far", "Poem Scroll"),
    "lord_finders_keepers": ("near", "Ledger: On Loan"), "luis_gama": ("far", "Law Book"), "mansa_moolah": ("far", "Sack of Gold"), "marajoara_potter": ("near", "Painted Bowl"),
    "marco_polo_neck": ("near", "Book of Marvels"), "mary_leaky": ("near", "Leaky Bucket"), "matsuo_basho": ("far", "Walking Staff"), "moa_hunter": ("far", "Bone-tipped Spear"),
    "moai_carver": ("near", "Basalt Toki"), "money_printer": ("near", "Printing Plate"), "mungo_fisher": ("near", "Net of Perch"), "mungo_ranger": ("near", "Ranger's Notebook"),
    "murasaki_shikibu": ("far", "A Page of a Tale"), "muslin_weaver": ("far", "Fold of Muslin"), "nankuanli_farmer": ("far", "Sheaf of Millet"), "ne_vunda": ("near", "The King's Letter"),
    "net_maker": ("far", "Cotton Net"), "neville_neanderthal": ("near", "Old Bone Flute"), "ngatu_maker": ("near", "Tapa Beater"), "not_a_druid": ("far", "Golden Sickle"),
    "nzinga": ("far", "Bow of the Queen"), "ochre_artist": ("near", "Engraved Ochre"), "ottobah_cugoano": ("near", "A Book of His Own"), "otzi_nice_man": ("near", "Copper Axe"),
    "palau_quarrier": ("far", "Clam-shell Adze"), "palmares_smith": ("far", "Glowing Hoe Blade"), "pandanus_weaver": ("near", "Half-made Mat"), "pemulwuy": ("far", "Three Spears"),
    "phosphate_digger": ("far", "Long Shovel"), "pig_painter": ("near", "Paint Tube"), "potato_farmer": ("far", "Bag of Potatoes"), "pounamu_carver": ("near", "Pounamu Blade"),
    "priest_king_probably": ("near", "Little Seal"), "queen_seondeok": ("near", "Peony Fan"), "rabindranath_tagore": ("far", "Cloth-bound Book"), "raffia_weaver": ("near", "Raffia Cloth"),
    "raft_builder": ("near", "Bamboo Paddle"), "rai_owner": ("near", "Betel Basket"), "ram_mohan_roy": ("near", "Newspaper"), "ramesses_pretty_good": ("near", "Statue of Himself"),
    "rani_lakshmibai": ("far", "Spyglass of the Rani"), "relief_carver": ("near", "Wooden Mallet"), "ri_meto": ("near", "Stick Chart"), "rubber_gatherer": ("far", "Split-cane Basket"),
    "scribe_of_debts": ("near", "Tablet of Debts"), "sei_shonagon": ("near", "Cypress Fan"), "soup_joumou_cook": ("far", "Joumou Squash"), "star_watcher": ("near", "Sighting Tube"),
    "takezaki_suenaga": ("near", "Handscroll"), "teosinte_breeder": ("near", "Big Cob of Maize"), "thor_hey_im_right_dahl": ("near", "Model of a Raft"), "toussaint_louverture": ("near", "Sheathed Sword"),
    "trung_nhi": ("near", "War Banner"), "trung_trac": ("near", "Bronze Sword"), "tsuda_umeko": ("near", "Lesson Book"), "tufuga_tatau": ("near", "Tattooing Comb"),
    "vasco_da_gamer": ("near", "Astrolabe Controller"), "wayfinder": ("near", "Steering Paddle"), "william_sheppard": ("near", "Field Notebook"), "word_keeper": ("near", "Pot in a Net"),
    "yijing": ("near", "Palm-leaf Manuscripts"), "zero_hero": ("far", "Shell of Zero"), "zheng_hey": ("near", "Admiral's Spyglass"), "zhou_da_guide": ("near", "Guide's Pennant"),
    "zumbi": ("far", "Spear of Palmares"),
}
#: A thing that shows only its end from the side.
LONGWAYS = ("basalt_hauler",)
#: Taller than this from the fist up or down, and slim: it stands on the floor.
STAFF = 55.0


def item_name(person: str) -> str:
    return f"history_item_{person}"


@lru_cache(maxsize=None)
def _art(person: str):
    """The groups of the thing, in cm from the fist: (path, paint) pairs, with
    ``up`` for a thing that points up."""
    art = overlay.load(f"history_{person}")
    hand = f"{HELD[person][0]}_hand"
    groups = [g for g in art.cells["front_3q" if person in LONGWAYS else "side"] if g.part == hand]
    els = [(segs, paint) for g in groups for segs, paint, _k in g.els]
    pts = [q for segs, _ in els for _c, ps in segs for q in ps]
    xs, ys = [x / UNIT for x, _ in pts], [y / UNIT for _, y in pts]
    tall, wide = max(ys) - min(ys), max(xs) - min(xs)
    return els, tall > STAFF and tall > 1.9 * wide, (min(xs), max(xs), min(ys), max(ys))


def grip_of(person: str) -> str:
    return "staff" if _art(person)[1] else "level"


def extent(person: str) -> Tuple[float, float, float]:
    """(near end, far end, half the height) of the item, in cm."""
    _els, up, (x0, x1, y0, y1) = _art(person)
    edge = 1.5
    if up:
        return -y1 - edge, -y0 + edge, max(abs(x0), abs(x1)) + edge
    return min(-2.0, x0 - edge), max(2.0, x1 + edge), max(abs(y0), abs(y1)) + edge


def paint(person: str) -> Callable:
    """The drawing of the thing: ``draw(pen, at, k)``, as those of ``held``."""
    els, up, _box = _art(person)

    def draw(p, at, k: float) -> None:
        for segs, ink in els:
            line = f'stroke="{_ink(ink["stroke"])}" stroke-width="{_line(ink["width"]):.2f}" stroke-linejoin="round" stroke-linecap="{ink["cap"]}"' if ink["width"] else ""
            d = overlay.to_d(segs, lambda q: at(-q[1] / UNIT, q[0] / UNIT) if up else at(q[0] / UNIT, q[1] / UNIT))
            p.out.append(f'<path d="{d}" fill="{ink["fill"]}" {line} opacity="{ink["opacity"]:.3g}"/>')
    return draw


THINGS = {item_name(person): paint(person) for person in HELD}

__all__ = ["HELD", "THINGS", "extent", "grip_of", "item_name", "paint"]
