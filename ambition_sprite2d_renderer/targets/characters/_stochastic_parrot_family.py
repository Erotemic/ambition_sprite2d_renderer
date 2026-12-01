"""Row timing shared by the two maintained Stochastic Parrot looks."""

CORE_ROWS = (
    ("idle", 8, 120, True),
    ("walk", 8, 95, True),
    ("fly", 10, 82, True),
    ("turnaround", 9, 82, False),
    ("turnaround_flight", 9, 74, False),
    ("dive_bomb", 9, 72, False),
    ("hover_peck", 10, 68, False),
    ("banked_strafe", 10, 74, False),
    ("slash", 8, 76, False),
    ("taunt", 10, 90, True),
    ("hurt", 4, 92, False),
    ("death", 8, 108, False),
)

LOOPS = frozenset(name for name, _, _, loop in CORE_ROWS if loop)
TURN_ANIMATIONS = frozenset({"turnaround", "turnaround_flight"})
TURN_ROWS = tuple(row for row in CORE_ROWS if row[0] in TURN_ANIMATIONS)
