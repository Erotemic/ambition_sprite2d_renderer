"""The foreground of a scene, in front of the play. No scene has one.

A scene is a backdrop: many rooms of any size use it, so it has no place in a
room. Its foreground hung on the view and slid over the room when the player
walked (Jon, 2026-12-26: "they should be absolute with respect to the scene, if
we're going to use them at all"). The game draws a foreground only at a place
that a backdrop recipe authors (`spatial.foreground` in `room_themes.json`), from
a picture in `scenes.LAYER_SOURCES`. A thing in front of one room is a scenery
card of that room.
"""

SIZE = 1024


def render(theme_key: str) -> None:
    """The foreground of a scene: none. The publisher names this function as
    what draws each scene's empty picture."""
    return None
