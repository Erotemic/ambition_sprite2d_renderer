"""Zeus Noodle: the final, storm-wielding incarnation of the FSM."""
from ._noodle_incarnation import Incarnation

ZEUS=Incarnation('zeus_noodle',display_name='Zeus Noodle',
    description='The final incarnation of the FSM. A towering elder god with a woven pasta body, flowing ivory noodle hair and beard, a golden laurel and a blue ceremonial cloak. Lightning gathers around his hands and his crown when he calls the storm.',
    primary='attack_side',locomotion='walk',body_bbox=(477,242,246,588),feet=(600,830),
    portrait=(618,304,300,280),tags=['storm','elder_god'])
TARGETS=ZEUS.target()
