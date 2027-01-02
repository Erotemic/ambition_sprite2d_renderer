"""The palettes of the redrawn cast, for the second player who picks a character and for teams (see ``palette``).

``SWAPS``: character -> (the prefix of its colours, {name of the swap: palette}). ``TEAMS``: character -> the swap that it wears in the
red, the blue, the green and the gold team; ``None`` is its own colours. The forms of one character have the same swaps under the same
names, so that it stays the same person when it changes.
"""
_mallory = dict(
    crimson=dict(coat="#8a2436", lining="#3c0f1a", vest="#2f2f52", hair="#3a2b42", brow="#1d151e", hair_lt="#6a5570"),
    azure=dict(coat="#2a5fae", lining="#10264e", vest="#3a2f5a", hair="#2f8fd0", brow="#174a72", cloth="#2f3a5a", boot="#33456e", glove="#33456e"),
    jade=dict(coat="#23594f", lining="#0f2c28", vest="#8a6a24", hair="#8a3fb0", brow="#401c58"),
    amber=dict(coat="#c48a24", lining="#5a3a10", vest="#5a2340", hair="#b0482a", brow="#5a2010", gold="#fff0b0", cloth="#4a3040"),
    ivory=dict(coat="#d9d3c4", lining="#6a6354", vest="#3f6b63", hair="#e0a040", brow="#7a4d18", cloth="#5a5148"))
_chaos = dict(
    crimson=dict(red="#9c1730", hair="#5a4468", mass="#1f1626", rim="#c3142c"), azure=dict(red="#1f55a0", hair="#2f9ae8", mass="#0f2f5a", rim="#2f7ae0", black="#222a40"),
    jade=dict(red="#1f6f60", hair="#a24be0", mass="#35104f", rim="#8a3ae0", black="#1f302d"), amber=dict(red="#c8861c", hair="#dc5a2c", mass="#4a1a10", rim="#e0901c", gold="#fff0b0", black="#3f2a35"),
    ivory=dict(red="#d5ccb8", hair="#f2ae3c", mass="#7a4a12", rim="#d98a2a", black="#5a5148", gold="#c98a1e"))
_heart = dict(
    crimson=dict(lining="#a5152f", hair="#5a4468", mass="#1f1626"), azure=dict(lining="#1f55a0", hair="#2f9ae8", mass="#0f2f5a", black="#222a40"), jade=dict(lining="#1f6f60", hair="#a24be0", mass="#35104f", black="#1f302d"),
    amber=dict(lining="#c8861c", hair="#dc5a2c", mass="#4a1a10", black="#3f2a35"), ivory=dict(black="#e2dbcb", lining="#3f8a7c", hair="#f2ae3c", mass="#7a4a12", gold="#d9961e"))

SWAPS = {
    "alice": ("", dict(rose=dict(coat="#a83a55", lapel="#f3b3b6", lining="#5c1c30", hair="#4a2338", knit="#2d4a6b", cuff="#c98a3a"), sapphire=dict(coat="#2c55a8", lapel="#a9c8f5", lining="#152a5a", hair="#3a2a24", knit="#e0a12a", boot="#3a4a7a", boot_far="#33426e"),
                       meadow=dict(coat="#5a8a35", lapel="#d6e08a", lining="#2c4a1c", hair="#b5532a", knit="#e0a12a", boot="#6b4426", boot_far="#5e3b20"), honey=dict(coat="#d99a28", lapel="#ffe9a8", lining="#6a4410", hair="#5a2a48", knit="#7a2a5a", cuff="#7a2a5a"),
                       night=dict(coat="#2c2f45", lapel="#8d93b8", lining="#15172a", hair="#d8dcec", knit="#6d3fa0", boot="#3b3f63", boot_far="#33375a", gem="#ff9ad5"))),
    "bob": ("b_", dict(ember=dict(shirt="#8e2f2a", vest="#3a3540", cloth="#5a4a48", zig="#8e2f2a", roll="#e6a08a", lens="#ffcf5a"), arctic=dict(shirt="#4a7f9c", vest="#eef3f8", cloth="#566179", zig="#4a7f9c", roll="#bfe3f2", scarf="#f7fbff"),
                       forest=dict(shirt="#3c6b3e", vest="#d9c07a", strap="#8a6a2a", cloth="#4c4a3a", zig="#3c6b3e", roll="#a8cf9a"), amber=dict(shirt="#d9961e", vest="#4a3560", cloth="#5a4a3a", zig="#a8660f", roll="#ffe0a0"))),
    "eve": ("e_", dict(ember=dict(cloak="#a83f3a", cloak_lt="#e58258", cloak_pk="#f3ab74", cloak_cy="#ffe29a", tunic="#7a2f3c", tunic_hem="#b8555a", cuff="#e58f6f", cloth="#5a2733", button="#e58258"), sea=dict(cloak="#2f7f93", cloak_lt="#74c3cf", cloak_pk="#a5e3e2", cloak_cy="#f6d98a", tunic="#2b5a78", tunic_hem="#5b9ab8", cuff="#8ccbd6", cloth="#264a63", button="#74c3cf"),
                       moss=dict(cloak="#55803f", cloak_lt="#9cc06a", cloak_pk="#c6dc8f", cloak_cy="#8fd8c8", tunic="#4c6136", tunic_hem="#86a35c", cuff="#b4cf8a", cloth="#3f4f30", button="#9cc06a"), sun=dict(cloak="#d0962a", cloak_lt="#f0c860", cloak_pk="#ffe7a0", cloak_cy="#e88a5a", gold="#7a3a2a", star="#fff0b0", tunic="#8a5a24", tunic_hem="#c08a3c", cuff="#f3d58a", cloth="#5f3f22", button="#f0c860"),
                       # Before she mastered invisibility she was a ninja: black, with a little red.
                       shadow=dict(cloak="#2b2a36", cloak_lt="#454455", cloak_pk="#5a586c", cloak_cy="#8e2f3a", cloak_sh="#14131c", gold="#9a3340", star="#d9dce6", tunic="#25242e", tunic_hem="#4b4a5a", cuff="#54525f", cloth="#1f1e27", button="#9a3340", belt="#5a2a2e", boot="#35333f", sole="#1a1920"),
                       snow=dict(cloak="#e4e6ef", cloak_lt="#f6f8fd", cloak_pk="#ffffff", cloak_cy="#b9e4f2", cloak_sh="#8d93ab", gold="#a9b6d6", star="#fbd23c", tunic="#cdd2e2", tunic_hem="#f3f5fb", cuff="#ffffff", cloth="#aab0c6", button="#8d97b8", belt="#8a90a8", boot="#d9dcE6", sole="#7d8298"))),
    "fia": ("f_", dict(crimson=dict(coat="#a8383c", lining="#5a1c22", band="#e8c25a", cloth="#33303a"), navy=dict(coat="#3f5688", lining="#22305a", band="#e8a23c", cloth="#3c3a44"), olive=dict(coat="#7f8a4a", lining="#454d28", band="#d0622e", cloth="#4a4036"), gold=dict(coat="#e8b53a", lining="#80581a", band="#5a3a8a", cloth="#4a3c50"))),
    "galwah": ("g_", dict(wine=dict(coat="#7a2438", trim="#e0a0a0", lining="#3c111c", cloth="#8f8a94"), royal=dict(coat="#2f4384", trim="#a9b8ea", lining="#18234a", cloth="#c9b48a"), amber=dict(coat="#c08a2a", trim="#fff0b8", lining="#5a3c10", cloth="#5a4a58"), ink=dict(coat="#34323e", trim="#c9a24a", lining="#191820", cloth="#6a5a80"))),
    "oiler": ("o_", dict(brick=dict(coat="#9c4030", wrap="#fbe7b8", apron="#3b3f52", trim="#4a3a34"), jade=dict(coat="#2c7a62", wrap="#e2f3df", apron="#6b5a2e", trim="#6b5a2e"), amber=dict(coat="#cf942a", wrap="#fff3cf", apron="#4a3a5a", trim="#4a3a5a", gold="#fff0b0"), plum=dict(coat="#6a3a78", wrap="#f3dcef", apron="#3f3a52", trim="#4a3a62"))),
    "earl": ("ge_", dict(red=dict(blue="#8e1f2c", blue_lt="#d2545a", red="#2f56c0"), green=dict(blue="#2b5a3a", blue_lt="#64a878"), amber=dict(blue="#b5781c", blue_lt="#eebb58", gold="#fff0a8"), white=dict(blue="#c8cede", blue_lt="#f2f5fb", black="#3a3f58", gold="#d9961e"))),
    "sybil": ("sy_", dict(
        # Her first colours, with the hair of that drawing.
        violet=dict(shoe="#ffd23c", shoe_sh="#f0b32f", tunic="#843fa0", tunic_sh="#6b3288", gold="#ffd23c", gold_sh="#f0b32f", cloth="#4c305c", cloth_sh="#3a2349", sole="#3b2545", hair="#4b1f40", hair_lt="#96385e", hair_sh="#301530", brow="#2c1429"),
        crimson=dict(tunic="#b02a3a", gold="#ffd76a", shoe="#ffd76a", cloth="#3a2a30", sole="#261a1e"), sapphire=dict(tunic="#2c5cb8", cloth="#26304f", sole="#1a2138"), jade=dict(tunic="#2f8a55", cloth="#2c3f3a", sole="#1d2b28"),
        amber=dict(tunic="#e79a1c", gold="#fff3cf", shoe="#fff3cf", cloth="#4a2f33", sole="#2e1d20"), onyx=dict(tunic="#2d3038", gold="#ffc93c", shoe="#ffc93c", cloth="#3c3f4a", sole="#1c1d23"), ivory=dict(tunic="#efe6d2", gold="#d9962a", shoe="#d9962a", cloth="#5a4436", sole="#3a2b22"), rose=dict(tunic="#e0679a", gold="#fff0dc", shoe="#8a3a4c", cloth="#8a3d62", sole="#452136"))),
    "mallory": ("ml_", _mallory), "chaos": ("mf_", _chaos), "heart": ("mf_", {k: dict(red=_chaos[k]["red"] if k != "ivory" else "#3f8a7c") | v for k, v in _heart.items()}),
}
#: The targets that are drawn once for all their palettes: a palette is published
#: as masks and colours (``authoring/recolour.py``), and not as its own pictures.
RECOLOURED = {"alice_v3": "alice", "bob_v2": "bob", "eve_v2": "eve", "fia_v4": "fia", "galwah_v2": "galwah", "oiler_v2": "oiler", "oiler_buff_v2": "oiler", "sybil_v2": "sybil",
              "mallory_v2": "mallory", "mallory_malice_v2": "chaos", "mallory_heart_of_gold_v2": "heart"}
_forms = ("crimson", "azure", "jade", "amber")
TEAMS = {"alice": ("rose", "sapphire", "meadow", "honey"), "bob": ("ember", "arctic", "forest", "amber"), "eve": ("ember", "sea", "moss", "sun"), "fia": ("crimson", "navy", "olive", "gold"), "galwah": ("wine", "royal", None, "amber"),
         "oiler": ("brick", None, "jade", "amber"), "earl": ("red", None, "green", "amber"), "sybil": ("crimson", "sapphire", "jade", "amber"), "mallory": _forms, "chaos": _forms, "heart": _forms}


def looks_of(target):
    """The looks of ``target`` that are only other colours: name of the target -> palette."""
    return {f"{target}_{name}": palette for name, palette in SWAPS[RECOLOURED[target]][1].items()} if target in RECOLOURED else {}
